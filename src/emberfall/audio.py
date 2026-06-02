from __future__ import annotations

import math
import shutil
import struct
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

SAMPLE_RATE = 22_050


@dataclass(slots=True)
class AudioSettings:
    enabled: bool = True
    player: str | None = None
    volume: float = 0.35


def chiptune_theme(duration: float = 3.0) -> bytes:
    notes = [220.0, 261.63, 329.63, 392.0, 329.63, 261.63, 293.66, 246.94]
    return _wav_bytes(_melody(notes, duration, wave_shape="square"))


def sound_effect(name: str) -> bytes:
    if name == "treasure":
        return _wav_bytes(_melody([659.25, 880.0, 1174.66], 0.35, wave_shape="triangle"))
    if name == "hit":
        return _wav_bytes(_noise_sweep(0.22, 150.0, 70.0))
    if name == "step":
        return _wav_bytes(_noise_sweep(0.08, 90.0, 55.0))
    return _wav_bytes(_melody([440.0], 0.1, wave_shape="square"))


def ensure_audio_assets(directory: str | Path) -> list[Path]:
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    assets = {
        "theme.wav": chiptune_theme(),
        "treasure.wav": sound_effect("treasure"),
        "hit.wav": sound_effect("hit"),
        "step.wav": sound_effect("step"),
    }
    written: list[Path] = []
    for filename, data in assets.items():
        target = path / filename
        if not target.exists() or target.read_bytes()[:4] != b"RIFF":
            target.write_bytes(data)
        written.append(target)
    return written


def sound_command(path: Path, settings: AudioSettings | None = None) -> list[str]:
    settings = settings or AudioSettings()
    if not settings.enabled or settings.player == "none":
        return []
    if settings.player:
        return [settings.player, str(path)]
    for candidate in ("paplay", "aplay", "ffplay"):
        if shutil.which(candidate):
            if candidate == "ffplay":
                return [candidate, "-nodisp", "-autoexit", "-loglevel", "quiet", str(path)]
            return [candidate, str(path)]
    return []


def play_sound(path: Path, settings: AudioSettings | None = None) -> None:
    command = sound_command(path, settings)
    if not command:
        return
    try:
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return


def _melody(notes: list[float], duration: float, *, wave_shape: str) -> list[int]:
    total_samples = max(1, int(SAMPLE_RATE * duration))
    samples: list[int] = []
    for index in range(total_samples):
        note = notes[int(index / total_samples * len(notes))]
        phase = (index * note / SAMPLE_RATE) % 1.0
        if wave_shape == "triangle":
            value = 2.0 * abs(2.0 * phase - 1.0) - 1.0
        else:
            value = 1.0 if phase < 0.5 else -1.0
        envelope = min(1.0, index / 800) * min(1.0, (total_samples - index) / 1200)
        samples.append(int(value * 11000 * envelope))
    return samples


def _noise_sweep(duration: float, start: float, end: float) -> list[int]:
    total_samples = max(1, int(SAMPLE_RATE * duration))
    samples: list[int] = []
    seed = 0xACE1
    for index in range(total_samples):
        seed ^= (seed << 7) & 0xFFFF
        seed ^= seed >> 9
        seed ^= (seed << 8) & 0xFFFF
        frequency = start + (end - start) * (index / total_samples)
        gate = 1 if math.sin(index * frequency / SAMPLE_RATE * math.tau) > 0 else -1
        noise = 1 if seed & 1 else -1
        envelope = max(0.0, 1.0 - index / total_samples)
        samples.append(int(gate * noise * 9000 * envelope))
    return samples


def _wav_bytes(samples: list[int]) -> bytes:
    from io import BytesIO

    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(b"".join(struct.pack("<h", sample) for sample in samples))
    return buffer.getvalue()
