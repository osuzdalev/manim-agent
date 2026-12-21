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


class BassVoice:
    """Original, close-miked British bass preset for the verified Kokoro v1 export.

    Only synthesis changes. The stock voice archive and the ONNX file are read
    only. All application of the preset happens before adding the score.
    """

    weights = (("bm_lewis", 0.62), ("bm_george", 0.22), ("am_onyx", 0.16))
    pitch_ratio = 0.765
    # Lower the resonances modestly. Compensate for this exact ratio when
    # generating phoneme lengths so consonants and visual cues stay in sync.
    up, down = 25, 23

    def __init__(self, model_path, voice_path):
        import numpy as np
        import onnx
        import onnxruntime as rt
        from kokoro_onnx import Kokoro

        # Feed a lower pitch contour to the decoder, retaining the original
        # timing and variation. Session-local initializers avoid resynthesizing
        # already rendered speech or editing the downloaded model.
        model = onnx.load(model_path)
        options = rt.SessionOptions()
        wanted = {"encoder.predictor.F0_proj.weight": (1, 256, 1), "encoder.predictor.F0_proj.bias": (1,)}
        self._keep_alive = []
        for initializer in model.graph.initializer:
            name = initializer.name
            if name in wanted:
                raw = onnx.numpy_helper.to_array(initializer)
                if raw.shape != wanted[name] or raw.dtype != np.float32:
                    raise ValueError(f"Unexpected shape or type for {name}")
                data = np.ascontiguousarray(raw * self.pitch_ratio, dtype=np.float32)
                tensor = rt.OrtValue.ortvalue_from_numpy(data)
                options.add_initializer(name, tensor)
                self._keep_alive.append((data, tensor))
        del model
        if len(self._keep_alive) != len(wanted):
            raise ValueError("The bass preset needs the verified Kokoro v1 pitch projection.")
        session = rt.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.engine = Kokoro.from_session(session, str(voice_path))
        self.style = sum(amount * self.engine.get_voice_style(key) for key, amount in self.weights)

    def get_voices(self):
        return ["bass"]

    def create(self, text, voice, speed, lang):
        from scipy.signal import resample_poly

        if voice != "bass" or lang != "en-gb":
            raise ValueError("The bass narrator expects British English.")
        x, rate = self.engine.create(text, voice=self.style, speed=speed * self.up / self.down, lang=lang)
        return resample_poly(x, self.up, self.down), rate


def finish_bass(audio, rate):
    """Gentle vocal EQ and smooth dynamics. Preserve headroom for the mix."""
    import numpy as np
    from scipy import signal
    from scipy.ndimage import uniform_filter1d

    x = np.asarray(audio, dtype=np.float64)
    x = signal.sosfilt(signal.butter(2, 43, btype="highpass", fs=rate, output="sos"), x)
    # Centre Hz, dB, Q. Keep body below the boxy low midrange and retain
    # consonant detail on a phone speaker where the fundamental may disappear.
    for frequency, gain, q in [(118, 5.1, 0.79), (385, -3.3, 1.14), (2880, 2.4, 0.78), (6150, 1.2, 1.3)]:
        w = 2 * np.pi * frequency / rate
        alpha = np.sin(w) / (2 * q)
        a = 10 ** (gain / 40)
        mid = -2 * np.cos(w)
        x = signal.lfilter([1 + alpha * a, mid, 1 - alpha * a], [1 + alpha / a, mid, 1 - alpha / a], x)

    x *= 0.55 / max(float(np.percentile(np.abs(x), 99.86)), 1e-6)
    low = signal.sosfilt(signal.butter(2, 260, btype="lowpass", fs=rate, output="sos"), x)
    x += 0.095 * (np.tanh(4.5 * low) - 1.4 * low)
    power = uniform_filter1d(x * x, size=int(0.042 * rate))
    db = 10 * np.log10(np.maximum(power, 1e-12))
    reduction = 1.12 * np.logaddexp(0, (db + 20) / 2)
    x *= 10 ** (-uniform_filter1d(reduction, size=int(0.036 * rate)) / 20)
    x *= 0.14 / max(float(np.sqrt(np.mean(x * x))), 1e-6)
    return 0.79 * np.tanh(1.28 * x)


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
    for attempt in range(4):
        if speed > 1.14:
            break
        sound, sr = engine.create(
            text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us"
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
            if voice == "bass":
                sound = finish_bass(sound, rate)
            else:
                sound *= min(0.13 / np.sqrt(np.mean(sound**2)), 0.82 / np.abs(sound).max())
            smooth = np.linspace(0, 1, n)
            sound[:n] *= smooth
            sound[-n:] *= smooth[::-1]
            return np.rint(sound * 32767).astype("<i2").tobytes(), speed
        if requested < 1 or speed >= 1.14:
            break
        # Discrete phoneme lengths do not scale perfectly with speed. Always
        # try the allowed ceiling once before declaring the cue too long.
        speed = 1.14 if attempt == 2 else min(1.14, speed * (len(sound) / requested) * 1.025)
    raise ValueError("Shorten the line or give it more time. The reading would need to be rushed.")


def narrate(source, folder, engine, voice, speed):
    target = folder / f"{source.stem}.wav"
    log = target.with_suffix(".json")
    if target.exists() or log.exists():
        raise ValueError(f"Existing take in {folder}. Use --out with a new directory.")
    duration, lines = read_script(source)
    if not 0.65 <= speed <= 1.14:
        raise ValueError("Choose a guide speed between 0.65 and 1.14")
    if voice not in engine.get_voices() or (
        voice != "bass" and not voice.startswith(("af_", "am_", "bf_", "bm_"))
    ):
        raise ValueError("Choose bass or a stock American or British English voice")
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
    parser.add_argument(
        "--voice",
        default="bass",
        help="Deep British bass (default) or an English Kokoro voice, e.g. af_heart",
    )
    parser.add_argument(
        "--speed", type=float, help="Guide speed, 0.65–1.14. Default 0.96 for bass, 1 for stock voices"
    )
    parser.add_argument("--models", type=Path, default=HOME, help="Directory holding the two model files")
    args = parser.parse_args()
    if args.speed is None:
        args.speed = 0.96 if args.voice == "bass" else 1.0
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
        if args.voice == "bass":
            try:
                import onnx  # noqa: F401
                import scipy  # noqa: F401
            except ImportError:
                parser.error(
                    "The bass preset needs onnx and scipy in the local voice runtime. See references/sound.md."
                )
            engine = BassVoice(*files)
        else:
            engine = Kokoro(*files)
        track = narrate(source, folder, engine, args.voice, args.speed)
    except (ValueError, TypeError, OSError, wave.Error) as exc:
        parser.exit(1, f"Narration failed. {exc}\n")
    print(f"Generated {track} with the {args.voice} voice. Check pronunciation and cue timing.")


if __name__ == "__main__":
    main()
