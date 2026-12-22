"""Turn a dry spoken line into a daemon, an iron voice or a gradual possession.

Use one of --text, --text-file or a WAV path. Text uses the local bass narrator.
The previous recording is never overwritten. Only apply this to a vocal track.
"""

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = Path(os.environ.get("MANIM_AGENT_HOME") or Path.home() / ".manim-agent").expanduser() / "effects/.venv"
PRESETS = ("daemon", "iron", "possession")


def use_runtime():
    """Use the separate local audio environment without modifying a CE project."""
    from importlib.util import find_spec

    if all(
        find_spec(name)
        for name in ("numpy", "scipy", "soundfile", "pyworld", "parselmouth", "pyloudnorm", "pkg_resources")
    ):
        return
    interpreter = RUNTIME / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not interpreter.is_file() or Path(sys.prefix).resolve() == RUNTIME.resolve():
        raise ValueError(
            "The optional voice effects are not installed. Run: manim-agent setup --effects"
        )
    result = subprocess.run(
        [str(interpreter), "-B", str(Path(__file__).resolve()), *sys.argv[1:]], check=False
    )
    sys.exit(result.returncode)


def speak(text, speed, work):
    """Use the same verified bass synthesizer as the ordinary narration command."""
    if not text.strip():
        raise ValueError("There are no words to read")
    if not 0.65 <= speed <= 1.14:
        raise ValueError("Choose a speed between 0.65 and 1.14")
    import numpy as np
    import soundfile as sf

    # Text mode is for free-standing lines. For a timed performance, start
    # with a recorded WAV or use narrate.py and an authored cue sheet.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    script = work / "Speech.json"
    written = []
    elapsed = 0.28
    for line in lines:
        stop = elapsed + max(4.0, 0.65 * len(line.split()) / speed + 1.5)
        written.append([elapsed, stop, line])
        elapsed = stop + 0.35
    script.write_text(json.dumps({"duration": elapsed, "lines": written}), encoding="utf-8")
    command = [
        sys.executable,
        "-B",
        str(HERE / "narrate.py"),
        str(script),
        "--voice",
        "bass",
        "--speed",
        str(speed),
        "--out",
        str(work / "takes"),
    ]
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=False)
    if result.returncode:
        raise ValueError("The bass reader could not fit this passage. Check its message above.")
    recording = work / "takes/Speech.wav"
    info = recording.with_suffix(".json")
    timing = json.loads(info.read_text(encoding="utf-8"))["timing"]
    audio, sr = sf.read(recording, dtype="float64")
    parts = [np.zeros(round(0.28 * sr))]
    for lo, hi, _, _ in timing:
        parts.append(audio[round(lo * sr) : round(hi * sr)])
        parts.append(np.zeros(round(0.43 * sr)))
    return np.concatenate(parts)


def read_audio(path):
    import soundfile as sf
    from scipy.signal import resample_poly

    if not path.is_file():
        raise ValueError(f"No recording at {path}")
    if path.suffix.lower() not in (".wav", ".flac", ".aif", ".aiff"):
        raise ValueError("Supply the dry vocal as WAV, AIFF or FLAC")
    x, sr = sf.read(path, dtype="float64", always_2d=True)
    if x.shape[1] not in (1, 2):
        raise ValueError("Supply a mono or stereo voice track")
    if sr < 8000:
        raise ValueError("Input sample rate is too low")
    x = x.mean(axis=1)
    g = math.gcd(sr, 24000)
    return resample_poly(x, 24000 // g, sr // g) if sr != 24000 else x


def chunks(x, opts):
    """Bound analysis memory on longer recordings and preserve silence."""
    import numpy as np
    from monster_dsp import F, master, process, samples, smoothstep, stereo

    if len(x) <= samples(22):
        return process(x, **opts)
    out = np.zeros((len(x) + samples(2.4), 2), dtype=np.float64)
    weight = np.zeros(len(out))
    wet = opts["wet"]
    for start in range(0, len(x), samples(15)):
        left = max(0, start - samples(2))
        right = min(len(x), start + samples(17))
        part = x[left:right]
        if len(part) < samples(0.1):
            continue
        pos = np.arange(left, right + samples(2.4)) / F
        w = np.ones_like(pos)
        if left:
            w *= smoothstep(pos, start / F - 1, start / F + 1)
        if right < len(x):
            w *= 1 - smoothstep(pos, start / F + 14, start / F + 16)
        if np.max(abs(part)) > 1.0e-6:
            y = process(part, preset=opts["preset"] if opts["preset"] != "possession" else "daemon")
            out[left : left + len(w)] += y * w[:, None]
        weight[left : left + len(w)] += w
        if right == len(x):
            break
    out /= np.maximum(weight, 1.0e-8)[:, None]
    t = np.arange(len(out)) / F
    if opts["preset"] == "possession" or opts.get("turn"):
        times = opts.get("turn") or (len(x) / F * 0.09, len(x) / F * 0.72)
        wet = wet * smoothstep(t, *times)[:, None]
    raw = np.pad(x, (0, samples(2.4)))
    dry = stereo(raw, np.zeros_like(raw))
    out = (
        dry
        if opts["wet"] == 0
        else master(master(dry) * np.cos(wet * np.pi / 2) + out * np.sin(wet * np.pi / 2))
    )
    if not opts["tail"]:
        out = out[: len(x)]
        out[-samples(0.03) :] *= np.linspace(1.0, 0.0, samples(0.03))[:, None]
    return out


def render(x, dest, *, preset, wet, turn, timed, settings):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    if len(x) < 2400 or not np.isfinite(x).all() or np.max(abs(x)) <= 1.0e-6:
        raise ValueError("Expected at least 0.1 seconds of audible input")
    if not 0 <= wet <= 1:
        raise ValueError("The wet mix must be between 0 and 1")
    if turn and not 0 <= turn[0] < turn[1] <= len(x) / 24000:
        raise ValueError("Choose two increasing times within the recording")
    opts = {"preset": preset, "wet": wet, "turn": turn, "tail": not timed}
    if settings:
        config = json.loads(settings.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or set(config) - {"preset", "turn", "events", "intimate", "wet"}:
            raise ValueError("Unexpected recipe key")
        if config.get("preset", preset) not in PRESETS:
            raise ValueError("Unknown preset")
        if len(x) > 22 * 24000:
            raise ValueError("Use a single short take for a custom breath recipe")
        opts.update(config)
    y = chunks(x, opts)
    y = resample_poly(y, 2, 1, axis=0)
    if np.max(np.abs(y)) < 1e-6 or not np.all(np.isfinite(y)):
        raise ValueError("No usable output. Check the recording level.")
    y *= min(1.0, 0.90 / np.max(np.abs(y)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as file:
        sf.write(file, y, 48000, format="WAV", subtype="PCM_16" if timed else "PCM_24")
    return len(y) / 48000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("audio", nargs="?", type=Path, help="Dry voice recording (WAV, AIFF, FLAC)")
    source.add_argument("--text", help="Original line to speak with the deep narrator")
    source.add_argument("--text-file", type=Path, help="UTF-8 lines to read, separated by pauses")
    parser.add_argument("--out", type=Path, required=True, help="New stereo WAV file")
    parser.add_argument("--preset", choices=PRESETS, default="daemon")
    parser.add_argument("--speed", type=float, default=0.80, help="Reading speed in text mode")
    parser.add_argument("--wet", type=float, default=1.0, help="0 for dry, 1 for full effect")
    parser.add_argument(
        "--turn",
        nargs=2,
        type=float,
        metavar=("START", "END"),
        help="Fade from human to effect between these seconds",
    )
    parser.add_argument(
        "--timed",
        action="store_true",
        help="For Manim. Keep timeline duration and write 16-bit stereo. Default output retains the effect tail.",
    )
    parser.add_argument("--recipe", type=Path, help="Optional JSON settings for a specific short performance")
    args = parser.parse_args()
    target = args.out.expanduser().absolute()
    if target.exists() or target.is_symlink() or target.suffix.lower() != ".wav":
        parser.error("Choose a new WAV path. Existing recordings are never overwritten.")
    if (HERE.parent / "SKILL.md").is_file() and target.resolve().is_relative_to(HERE.parent):
        parser.error("Use a project folder outside the installed plugin.")
    try:
        use_runtime()
        with tempfile.TemporaryDirectory() as work:
            if args.audio is not None:
                x = read_audio(args.audio.expanduser())
            else:
                text = (
                    args.text
                    if args.text is not None
                    else args.text_file.expanduser().read_text(encoding="utf-8")
                )
                x = speak(text, args.speed, Path(work))
            seconds = render(
                x,
                target,
                preset=args.preset,
                wet=args.wet,
                turn=args.turn,
                timed=args.timed,
                settings=args.recipe,
            )
    except (ValueError, TypeError, ImportError, OSError, RuntimeError, IndexError) as exc:
        parser.exit(1, f"Voice effect failed. {exc}\n")
    print(f"{target} · {seconds:.3f} s · stereo 48 kHz")


if __name__ == "__main__":
    main()
