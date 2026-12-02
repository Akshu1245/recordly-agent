# recordly-agent

Open-source, **dual-mode (Manual + AI Agent)** walkthrough video recorder inspired by [Recordly](https://github.com/webadderallorg/Recordly), built **Windows-first** (with Linux support next).

## Why this exists
- **AI Agent Mode:** Any AI agent (Antigravity, Claude Code, Cursor) writes a declarative `storyboard.json` and runs one CLI command (`python -m recordly_agent build storyboard.json -o demo.mp4`) — **no brittle OS pixel coordinates**. Browser scenes use semantic DOM locators with an injected smooth Bézier cursor, click-ripple animations, and Recordly-style gradient/rounded framing.
- **Manual Mode:** Humans can launch `python -m recordly_agent manual -o demo.mp4` for interactive desktop capture (via FFmpeg `gdigrab` on Windows) or edit/re-render any `storyboard.json` by hand.

## Quick Start (Windows 11)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
# Optional for MP4 compositing & desktop manual capture:
winget install Gyan.FFmpeg
```

### Run an AI-automated walkthrough
```powershell
.\.venv\Scripts\python.exe -m recordly_agent build examples/taskfactory_demo.json -o demo.mp4
```

### Run manual desktop capture
```powershell
.\.venv\Scripts\python.exe -m recordly_agent manual -o manual_demo.mp4 --duration 30
```

## Storyboard Schema
```json
{
  "title": "TaskFactory Walkthrough",
  "width": 1280,
  "height": 720,
  "fps": 30,
  "scenes": [
    {"type": "title_card", "title": "TaskFactory", "subtitle": "5/5 Harbor Verified", "duration_sec": 3.0},
    {"type": "terminal", "title": "Verification", "lines": ["$ python -m tf.submission_check --stage run", "101/101 run stage checks pass"], "duration_sec": 4.0},
    {"type": "browser", "url": "http://127.0.0.1:8765", "actions": [{"action": "wait", "ms": 1500}, {"action": "scroll", "y": 400}]}
  ]
}
```

## Roadmap
- [x] **Windows 11:** Declarative storyboard engine, Playwright DOM cursor/ripple recorder, HTML title/terminal scenes, offline Windows SAPI5 TTS, manual FFmpeg `gdigrab` wrapper, unit tests.
- [ ] **Linux:** X11/Wayland (`x11grab` / `wf-recorder`) manual capture backend and `piper-tts` / `edge-tts` defaults.
