"""Storyboard schema, validation, and HTML scene generators (title_card & terminal)."""
from __future__ import annotations

import html
import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Scene:
    type: str
    title: str = ""
    subtitle: str = ""
    url: str = ""
    lines: list[str] = field(default_factory=list)
    actions: list[dict] = field(default_factory=list)
    narration: str = ""
    duration_sec: float = 3.0


@dataclass
class Storyboard:
    title: str
    width: int = 1280
    height: int = 720
    fps: int = 30
    scenes: list[Scene] = field(default_factory=list)


VALID_TYPES = {"title_card", "terminal", "browser"}


def load_storyboard(path: Path) -> Storyboard:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ValueError("storyboard must be a JSON object with a non-empty 'scenes' list")
    scenes: list[Scene] = []
    for idx, raw in enumerate(data["scenes"]):
        stype = raw.get("type")
        if stype not in VALID_TYPES:
            raise ValueError(f"scene[{idx}]: invalid type {stype!r}; expected one of {sorted(VALID_TYPES)}")
        if stype == "browser" and not raw.get("url"):
            raise ValueError(f"scene[{idx}]: browser scene requires 'url'")
        scenes.append(Scene(
            type=stype,
            title=str(raw.get("title", "")),
            subtitle=str(raw.get("subtitle", "")),
            url=str(raw.get("url", "")),
            lines=[str(x) for x in raw.get("lines", [])],
            actions=list(raw.get("actions", [])),
            narration=str(raw.get("narration", "")),
            duration_sec=float(raw.get("duration_sec", 3.0)),
        ))
    return Storyboard(
        title=str(data.get("title", "Demo Walkthrough")),
        width=int(data.get("width", 1280)),
        height=int(data.get("height", 720)),
        fps=int(data.get("fps", 30)),
        scenes=scenes,
    )


def render_title_card_html(scene: Scene) -> str:
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
body{{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:linear-gradient(135deg,#0f172a 0%,#1e1b4b 50%,#0f172a 100%);
font-family:system-ui,-apple-system,sans-serif;color:#f8fafc;}}
.card{{padding:3rem 4rem;border-radius:24px;background:rgba(255,255,255,0.06);
border:1px solid rgba(255,255,255,0.14);box-shadow:0 30px 80px rgba(0,0,0,0.45);
text-align:center;max-width:820px;}}
h1{{margin:0 0 .75rem;font-size:3rem;letter-spacing:-0.02em;}}
p{{margin:0;font-size:1.35rem;color:#94a3b8;}}
</style></head><body><div class="card"><h1>{html.escape(scene.title)}</h1>
<p>{html.escape(scene.subtitle)}</p></div></body></html>"""


def render_terminal_html(scene: Scene) -> str:
    rows = "".join(
        f'<div class="line" style="animation-delay:{i * 0.35:.2f}s">{html.escape(l)}</div>'
        for i, l in enumerate(scene.lines)
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
body{{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:linear-gradient(135deg,#111827,#1f2937);font-family:ui-monospace,Consolas,monospace;}}
.win{{width:86%;max-width:1040px;background:#0b0f19;border-radius:16px;overflow:hidden;
box-shadow:0 28px 70px rgba(0,0,0,0.6);border:1px solid #263044;}}
.bar{{display:flex;align-items:center;gap:8px;padding:12px 16px;background:#131a29;color:#94a3b8;font-size:13px;}}
.dot{{width:12px;height:12px;border-radius:50%;}} .r{{background:#ef4444}} .y{{background:#f59e0b}} .g{{background:#22c55e}}
.body{{padding:22px 26px;color:#e2e8f0;font-size:16px;line-height:1.6;min-height:340px;}}
.line{{opacity:0;animation:fade .35s ease forwards;white-space:pre-wrap;}}
@keyframes fade{{to{{opacity:1;}}}}
</style></head><body><div class="win"><div class="bar"><span class="dot r"></span>
<span class="dot y"></span><span class="dot g"></span><span style="margin-left:8px">{html.escape(scene.title or "Terminal")}</span></div>
<div class="body">{rows}</div></div></body></html>"""
