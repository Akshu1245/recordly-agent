import json
from pathlib import Path

import pytest

from recordly_agent import cli
from recordly_agent.cursor import CURSOR_INIT_JS, bezier_path
from recordly_agent.storyboard import load_storyboard, render_terminal_html, render_title_card_html


def test_bezier_path_starts_and_ends_at_targets():
    pts = bezier_path(10, 20, 410, 320, steps=16)
    assert len(pts) == 17
    assert pts[0] == (10.0, 20.0)
    assert pts[-1] == (410.0, 320.0)


def test_storyboard_load_and_html_rendering(tmp_path):
    sb_file = tmp_path / "sb.json"
    sb_file.write_text(json.dumps({
        "title": "Test",
        "scenes": [
            {"type": "title_card", "title": "Hello <World>", "subtitle": "Sub"},
            {"type": "terminal", "title": "Term", "lines": ["$ echo hi", "hi"]},
        ],
    }), encoding="utf-8")
    sb = load_storyboard(sb_file)
    assert len(sb.scenes) == 2
    t_html = render_title_card_html(sb.scenes[0])
    assert "Hello &lt;World&gt;" in t_html
    term_html = render_terminal_html(sb.scenes[1])
    assert "$ echo hi" in term_html
    assert "recordly-cursor" in CURSOR_INIT_JS


def test_storyboard_rejects_invalid_scene(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"scenes": [{"type": "unknown"}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid type"):
        load_storyboard(bad)


def test_cli_doctor(capsys):
    assert cli.main(["doctor"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert "playwright" in out and "ffmpeg" in out
