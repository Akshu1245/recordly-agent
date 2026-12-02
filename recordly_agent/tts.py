"""Audio-first narration synthesis (Windows offline SAPI5) and duration probing."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def synthesize_wav(text: str, out_wav: Path) -> bool:
    """Synthesize narration text to a WAV file using Windows System.Speech (offline)."""
    if not text.strip() or os.name != "nt":
        return False
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SetOutputToWaveFile({str(out_wav)!r}); "
        f"$s.Speak({text!r}); "
        "$s.Dispose()"
    )
    cp = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    return cp.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 0


def wav_duration_sec(wav: Path) -> float:
    """Measure WAV duration using stdlib `wave` (no external binary required)."""
    import wave
    with wave.open(str(wav), "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        return frames / float(rate) if rate else 0.0
