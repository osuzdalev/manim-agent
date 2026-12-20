"""Make a local English guide track from a timed JSON script. Never overwrite a take.

The optional Kokoro ONNX environment and model files are separate from Manim.
This script does not install software, download models or send the text anywhere.
"""

import argparse
import hashlib
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

HOME = Path.home() / ".local/share/manim-studio/narration"
DIGESTS = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def read_script(source):
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("lines"), list):
        raise TypeError("Expected a duration and a list of timed lines")
    duration = data.get("duration")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("Expected a positive film duration in seconds")
    previous, spoken = 0, []
    for i, line in enumerate(data["lines"], 1):
        if not isinstance(line, list) or len(line) != 3:
            raise ValueError(f"Cue {i} needs [start, end, text]")
        lo, hi, text = line
        if (
            any(type(t) not in (float, int) or not math.isfinite(t) for t in (lo, hi))
            or not previous <= lo < hi <= duration
            or not isinstance(text, str)
            or not text.strip()
        ):
            raise ValueError(f"Invalid or overlapping cue {i}")
        previous = hi
        if not text.lstrip().startswith("["):
            spoken.append((lo, hi, text.strip()))
    if not spoken:
        raise ValueError("This script contains no spoken lines")
    return duration, spoken


def say(engine, text, voice, speed, seconds, rate=24_000):
    import numpy as np

    requested = round(seconds * rate)
    for _ in range(3):
        if speed > 1.14:
            break
        sound, sr = engine.create(
            text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us"
        )
        if sr != rate or not np.isfinite(sound).all():
            raise ValueError("Unexpected synthesizer output")
        active = np.where(np.abs(sound) > 0.0015)[0]
        if len(active) == 0:
            raise ValueError("Empty reading")
        sound = sound[max(0, active[0] - 720) : active[-1] + 2400]
        if len(sound) <= requested:
            n = min(len(sound) // 2, 180)
            if n < 1:
                raise ValueError("Empty reading")
            smooth = np.linspace(0, 1, n)
            sound[:n] *= smooth
            sound[-n:] *= smooth[::-1]
            sound *= min(0.13 / np.sqrt(np.mean(sound**2)), 0.82 / np.abs(sound).max())
            return np.rint(sound * 32767).astype("<i2").tobytes(), speed
        speed *= (len(sound) / requested) * 1.025
    raise ValueError("Shorten the line or give it more time. The reading would need to be rushed.")


def narrate(source, folder, engine, voice, speed):
    target = folder / f"{source.stem}.wav"
    log = target.with_suffix(".json")
    if target.exists() or log.exists():
        raise ValueError(f"Existing take in {folder}. Use --out with a new directory.")
    duration, lines = read_script(source)
    if not 0.65 <= speed <= 1.14:
        raise ValueError("Choose a guide speed between 0.65 and 1.14")
    if voice not in engine.get_voices() or not voice.startswith(("af_", "am_", "bf_", "bm_")):
        raise ValueError("This guide accepts a stock American or British English voice")
    rate = 24_000
    takes, timing = [], []
    for lo, hi, text in lines:
        try:
            pcm, actual = say(engine, text, voice, speed, hi - lo, rate)
        except ValueError as exc:
            raise ValueError(f"Cue at {lo:.2f} s. {exc}") from exc
        takes.append((round(lo * rate), pcm))
        timing.append([lo, round(lo + len(pcm) / (rate * 2), 3), round(actual, 3), text])
    folder.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as raw, wave.open(raw, "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        pos = 0
        for start, pcm in takes:
            file.writeframesraw(b"\0\0" * (start - pos))
            file.writeframesraw(pcm)
            pos = start + len(pcm) // 2
        file.writeframesraw(b"\0\0" * (round(duration * rate) - pos))
    with log.open("x", encoding="utf-8") as file:
        json.dump({"voice": voice, "timing": timing}, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--out", type=Path, help="Defaults to voice/ next to the script")
    parser.add_argument("--voice", default="af_heart")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--models", type=Path, default=HOME, help="Directory holding the two model files")
    args = parser.parse_args()
    source = args.script.expanduser().resolve()
    folder = (args.out or source.parent / "voice").expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != ".json":
        parser.error("Choose an existing scene JSON script.")
    installed = Path(__file__).resolve().parents[1]
    if (installed / "SKILL.md").is_file() and folder.is_relative_to(installed):
        parser.error("Create a project outside the installed skill first.")
    if any((folder / f"{source.stem}.{suffix}").exists() for suffix in ("wav", "json")):
        parser.error(f"Existing take in {folder}. Use --out with a new directory.")
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        # Only the user's preinstalled runtime is eligible for automatic use.
        # A model directory supplied on the command line is never executable.
        env = HOME / ".venv"
        python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        if python.is_file() and Path(sys.prefix).resolve() != env.resolve():
            result = subprocess.run(
                [str(python), "-I", str(Path(__file__).resolve()), *sys.argv[1:]], check=False
            )
            sys.exit(result.returncode)
        parser.error("Optional Kokoro ONNX runtime not found. See references/sound.md or supply a recording.")
    try:
        read_script(source)
        files = []
        for name, digest in DIGESTS.items():
            path = args.models / name
            with path.open("rb") as src:
                if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                    raise ValueError(f"Unexpected model file {path}")
            files.append(str(path))
        engine = Kokoro(*files)
        track = narrate(source, folder, engine, args.voice, args.speed)
    except (ValueError, TypeError, OSError, wave.Error) as exc:
        parser.exit(1, f"Narration failed. {exc}\n")
    print(f"Generated {track} with the stock {args.voice} voice. Check pronunciation and cue timing.")


if __name__ == "__main__":
    main()
