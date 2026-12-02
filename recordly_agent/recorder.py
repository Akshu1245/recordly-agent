"""Dual-mode recorder: AI storyboard capture (Playwright + FFmpeg) and manual desktop capture."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .cursor import CURSOR_INIT_JS, bezier_path
from .storyboard import Storyboard, render_terminal_html, render_title_card_html
from .tts import synthesize_wav, wav_duration_sec


def find_ffmpeg() -> str | None:
    """Locate ffmpeg from FFMPEG_BIN, PATH, or local Recordly ffmpeg-static."""
    candidates = [
        os.environ.get("FFMPEG_BIN"),
        shutil.which("ffmpeg"),
        r"D:\Recordly\node_modules\ffmpeg-static\ffmpeg.exe",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return str(c)
    return None


def check_prereqs() -> dict[str, bool]:
    pw_ok = False
    try:
        import playwright  # noqa: F401
        pw_ok = True
    except ImportError:
        pass
    return {
        "playwright": pw_ok,
        "ffmpeg": find_ffmpeg() is not None,
    }


def _run_browser_actions(page, actions: list[dict]) -> None:
    cx, cy = 640.0, 360.0
    for act in actions:
        kind = act.get("action")
        if kind == "wait":
            page.wait_for_timeout(int(act.get("ms", 1000)))
        elif kind == "scroll":
            page.mouse.wheel(0, int(act.get("y", 300)))
            page.wait_for_timeout(500)
        elif kind == "click":
            sel = act.get("selector") or act.get("text")
            loc = page.get_by_text(act["text"]).first if "text" in act else page.locator(sel).first
            loc.scroll_into_view_if_needed()
            box = loc.bounding_box()
            if box:
                tx, ty = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
                for px, py in bezier_path(cx, cy, tx, ty, steps=20):
                    page.mouse.move(px, py)
                    page.wait_for_timeout(16)
                page.mouse.click(tx, ty)
                cx, cy = tx, ty
                page.wait_for_timeout(int(act.get("after_ms", 600)))


def build_storyboard(sb: Storyboard, out_mp4: Path) -> Path:
    """Render all scenes via Playwright, optionally mux TTS + merge with FFmpeg."""
    from playwright.sync_api import sync_playwright

    work = Path(tempfile.mkdtemp(prefix="recordly-agent-"))
    clips: list[tuple[Path, Path | None, float]] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for idx, scene in enumerate(sb.scenes):
                dur = scene.duration_sec
                wav_path: Path | None = None
                if scene.narration:
                    w = work / f"scene_{idx}.wav"
                    if synthesize_wav(scene.narration, w):
                        wav_path = w
                        dur = max(dur, wav_duration_sec(w) + 0.5)

                vdir = work / f"vid_{idx}"
                vdir.mkdir(parents=True, exist_ok=True)
                ctx = browser.new_context(viewport={"width": sb.width, "height": sb.height}, record_video_dir=str(vdir),
                                          record_video_size={"width": sb.width, "height": sb.height})
                page = ctx.new_page()
                page.add_init_script(CURSOR_INIT_JS)
                if scene.type == "title_card":
                    page.set_content(render_title_card_html(scene))
                    page.wait_for_timeout(int(dur * 1000))
                elif scene.type == "terminal":
                    page.set_content(render_terminal_html(scene))
                    page.wait_for_timeout(int(dur * 1000))
                elif scene.type == "browser":
                    t0 = time.monotonic()
                    page.goto(scene.url, wait_until="networkidle")
                    _run_browser_actions(page, scene.actions)
                    elapsed_ms = (time.monotonic() - t0) * 1000.0
                    page.wait_for_timeout(max(500, int(dur * 1000 - elapsed_ms)))
                vid = page.video.path()
                ctx.close()
                clips.append((Path(vid), wav_path, dur))
            browser.close()

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_bin = find_ffmpeg()
        if ffmpeg_bin:
            norm_files: list[Path] = []
            for idx, (vid, wav, _dur) in enumerate(clips):
                seg = work / f"seg_{idx}.mp4"
                cmd = [ffmpeg_bin, "-y", "-i", str(vid)]
                if wav:
                    cmd += ["-i", str(wav), "-c:a", "aac", "-shortest"]
                else:
                    cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-c:a", "aac", "-shortest"]
                cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(sb.fps), str(seg)]
                subprocess.run(cmd, check=True, capture_output=True)
                norm_files.append(seg)
            concat_txt = work / "concat.txt"
            concat_txt.write_text("".join(f"file '{f.as_posix()}'\n" for f in norm_files), encoding="utf-8")
            subprocess.run([ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                            "-c", "copy", "-movflags", "+faststart", str(out_mp4)], check=True, capture_output=True)
            return out_mp4
        # Fallback when ffmpeg is absent: copy first/single scene webm
        fallback = out_mp4.with_suffix(".webm")
        shutil.copy(clips[0][0], fallback)
        return fallback
    finally:
        shutil.rmtree(work, ignore_errors=True)


def manual_capture(out_mp4: Path, duration_sec: int = 30, fps: int = 30) -> int:
    """Manual desktop capture on Windows (`gdigrab`) or Linux (`x11grab`)."""
    ffmpeg_bin = find_ffmpeg()
    if not ffmpeg_bin:
        raise SystemExit("ffmpeg not found. Install on Windows: winget install Gyan.FFmpeg")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    inp = ["-f", "gdigrab", "-framerate", str(fps), "-i", "desktop"] if os.name == "nt" \
        else ["-f", "x11grab", "-framerate", str(fps), "-i", os.environ.get("DISPLAY", ":0.0")]
    cmd = [ffmpeg_bin, "-y", *inp, "-t", str(duration_sec), "-c:v", "libx264",
           "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out_mp4)]
    print(f"[recordly-agent] Recording {duration_sec}s to {out_mp4} (press Ctrl+C or q to stop early)...", flush=True)
    return subprocess.run(cmd).returncode
