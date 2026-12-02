"""CLI entrypoint for recordly-agent."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .recorder import build_storyboard, check_prereqs, manual_capture
from .storyboard import load_storyboard


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="recordly-agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="check Playwright and FFmpeg availability")
    b = sub.add_parser("build", help="AI agent mode: render a storyboard JSON into a walkthrough video")
    b.add_argument("storyboard")
    b.add_argument("-o", "--out", default="demo.mp4")
    m = sub.add_parser("manual", help="Manual mode: record desktop directly via FFmpeg")
    m.add_argument("-o", "--out", default="manual_demo.mp4")
    m.add_argument("--duration", type=int, default=30)
    m.add_argument("--fps", type=int, default=30)
    a = ap.parse_args(argv)
    if a.cmd == "doctor":
        print(json.dumps(check_prereqs(), indent=1))
        return 0
    if a.cmd == "build":
        sb = load_storyboard(Path(a.storyboard))
        out = build_storyboard(sb, Path(a.out))
        print(f"wrote {out}")
        return 0
    if a.cmd == "manual":
        return manual_capture(Path(a.out), duration_sec=a.duration, fps=a.fps)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
