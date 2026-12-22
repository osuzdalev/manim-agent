"""Read script.toml aloud, measure every line, and lay the film out around the recording.

Runs in the voice environment (or the render one for engine = "command"). Unchanged
lines come from the cache, so a small edit costs seconds.
"""

import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import tomllib
import wave
from pathlib import Path

RATE = 24_000
# Silences measured in 21 of 3Blue1Brown's lessons (references/transcript-study.md), in seconds.
PAUSES = {
    "run": 0.45,  # the next line finishes the same thought
    "breath": 0.85,  # between two sentences, and after a question the next line answers at once
    "name": 1.1,  # before a new term gets its name
    "turn": 2.0,  # before a new part, or a result to look at
    "think": 4.0,  # after a question or a task the viewer should really try
}


def read_script(path):
    """Chapters of (key, pause, caption, spoken). A key names a moment that the scene can wait for."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    chapters = []
    for chapter in data.get("chapter", []):
        lines, seen = [], set()
        for line in chapter.get("line", []):
            key, text = line.get("key"), line.get("text", "").strip()
            pause = line.get("pause", PAUSES["breath"] if lines else 0.6)
            pause = PAUSES.get(pause, -1) if isinstance(pause, str) else pause
            if not key or key in seen or not text or not 0 <= pause < 60:
                raise ValueError(f"{chapter.get('scene')}: every line needs a unique key and some text. A pause is seconds or one of {', '.join(PAUSES)}")
            seen.add(key)
            lines.append((key, float(pause), text, line.get("say", text)))
        if not str(chapter.get("scene", "")).isidentifier() or not lines:
            raise ValueError("Every [[chapter]] needs a scene name and at least one [[chapter.line]]")
        chapters.append((chapter["scene"], float(chapter.get("tail", 1.2)), lines))
    if not chapters or len({c[0] for c in chapters}) != len(chapters):
        raise ValueError("script.toml needs chapters with different scene names")
    return chapters


def loose(path):
    """Lines whose pause has a name, or none. Those may stretch to meet the pace. Seconds and "think" stay as written."""
    out = set()
    for chapter in tomllib.loads(path.read_text(encoding="utf-8")).get("chapter", []):
        for n, line in enumerate(chapter.get("line", [])):
            pause = line.get("pause", "breath")
            if n and isinstance(pause, str) and pause != "think":
                out.add((chapter.get("scene"), line.get("key")))
    return out


def quiet(pcm, shortest=0.25):
    """Every pause in a recording as [start, end], counted as in the study of 3Blue1Brown's lessons:
    30 ms windows, 20 dB below the 75th percentile, a quarter of a second or more."""
    import numpy as np

    x = np.frombuffer(bytes(pcm), "<i2") / 32768
    hop = round(0.03 * RATE)
    if len(x) < hop:
        return []
    level = np.sqrt(np.mean(x[: len(x) // hop * hop].reshape(-1, hop) ** 2, axis=1))
    voiced = level[level > 1e-4]
    if not len(voiced):
        return []
    off = np.r_[False, level < np.percentile(voiced, 75) / 10, False].astype(int)
    edges = np.flatnonzero(np.diff(off)) * 0.03
    return [[round(float(a), 2), round(float(b), 2)] for a, b in zip(edges[::2], edges[1::2], strict=True) if b - a >= shortest - 1e-6]


def stretch(share, voiced, inside, fixed, named):
    """How much to scale the named pauses so that this share of the film is silent. The voice keeps its own speed.

    voiced and inside are the sound and the pauses within the lines, fixed the pauses written in seconds.
    No pause strays far from its measured length: a natural rhythm matters more than the average.
    """
    if not share or not named:
        return 1.0
    return min(max((share / (1 - share) * voiced - inside - fixed) / named, 0.8), 1.4)


def read_senses(path):
    """What each line is doing, in the writer's own words: a doubt, an example, the punchline. Optional, and never checked."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {(c.get("scene"), x.get("key")): str(x["sense"]) for c in data.get("chapter", []) for x in c.get("line", []) if x.get("sense")}


def pace(words, silence, total, chapters):
    """What the measured film feels like next to the lessons it learns from. Advice, never an error."""
    notes = []
    if not words or not total:
        return notes
    rate, still = words / total * 60, silence / total
    notes.append(f"Pace: {words / max(total - silence, 1) * 60:.0f} words a minute while speaking, {rate:.0f} with pauses. {still:.0%} is silence, against 22% in 3Blue1Brown's lessons")
    if rate > 175:
        notes.append("  dense: faster than Sanderson with a deeper, slower voice. Cut words or lengthen pauses")
    if still < 0.14 and words > 60:
        notes.append("  breathless: leave a breath between lines, and one real pause for the hardest step")
    lines = [line for _, _, group in chapters for line in group]
    for (key, _, text, _), after in zip(lines, [x[1] for x in lines[1:]] + [9], strict=True):
        longest = max(len(re.findall(r"[\w'’]+", x)) for x in re.split(r"(?<=[.!?])\s", text))
        if longest > 45:
            notes.append(f"  {key}: a sentence of {longest} words. Only one in fifteen of his is that long")
        if re.search(r"\b(pause|take a moment|have a guess|can you see|try it)\b", text, re.I) and after < 2:
            notes.append(f'  {key}: this gives the viewer a task and no time for it. Try pause = "think" on the next line')
    return notes


def by_command(template, text, speed):
    import numpy as np

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "line.wav"
        fill = {"{out}": str(out), "{text}": text, "{speed}": str(speed)}
        command = [re.sub(r"\{(out|text|speed)\}", lambda m: fill[m[0]], part) for part in template]
        subprocess.run(command, check=True)
        with wave.open(str(out), "rb") as src:
            if src.getsampwidth() != 2:
                raise ValueError("The voice command must write a 16-bit PCM WAV")
            rate = src.getframerate()
            pcm = np.frombuffer(src.readframes(src.getnframes()), "<i2").reshape(-1, src.getnchannels())
    x = pcm.mean(axis=1) / 32768
    loud = np.where(np.abs(x) > 0.0015)[0]
    if not len(loud):
        raise ValueError("The voice command wrote silence")
    if rate != RATE:
        from scipy.signal import resample_poly

        g = math.gcd(rate, RATE)
        x = resample_poly(x, RATE // g, rate // g)
        loud = np.where(np.abs(x) > 0.0015)[0]
    x = x[max(0, loud[0] - 720) : loud[-1] + 2400]
    x = x * min(0.14 / np.sqrt(np.mean(x**2)), 0.8 / np.abs(x).max())
    return np.rint(x * 32767).astype("<i2").tobytes()


def even_words(text, seconds):
    """Word times for a voice that reports none, shared out by length. Right to about a fifth of a second."""
    words = [w for w in text.split() if any(c.isalnum() for c in w)]
    size = [len(w) + 1.5 + 3 * w.endswith((".", "?", "!", ",", ":", ";")) for w in words]
    total, t, out = sum(size) or 1, 0.0, []
    for w, n in zip(words, size, strict=True):
        out.append([w, round(t, 3), round(t + seconds * (len(w) + 1) / total, 3)])
        t += seconds * n / total
    return out


def by_length(text):
    """Silent films still need time to read: about 15 characters a second."""
    return b"\0\0" * round(RATE * max(1.4, len(text) / 15))


def reader(settings, models):
    voice = settings["voice"]
    if voice["engine"] == "none":
        return by_length
    if voice["engine"] == "command":
        return lambda text: by_command(voice["command"], text, voice["speed"])
    engine = None

    def read(text):
        nonlocal engine
        import narrate

        if engine is None:
            engine = narrate.load_engine(voice["name"], models)
        pcm, _, words = narrate.say_timed(engine, text, voice["name"], voice["speed"], 60)
        return pcm, words

    return read


def build(project, settings, models, read=None):
    read = read or reader(settings, models)
    voice, work = settings["voice"], project / ".work/voice"
    cache = work / "lines"
    cache.mkdir(parents=True, exist_ok=True)
    identity = json.dumps([voice[k] for k in ("engine", "name", "speed", "command")])
    total, used, words = 0.0, set(), 0
    script = project / "script.toml"
    chapters, senses, flexible = read_script(script), read_senses(script), loose(script)

    def take(spoken):
        """PCM and word times, from the cache when the line has not changed."""
        path = cache / (hashlib.sha256((identity + spoken).encode()).hexdigest()[:24] + ".pcm")
        if not path.is_file() or not path.with_suffix(".json").is_file():
            got = read(spoken)
            pcm, times = got if isinstance(got, tuple) else (got, None)
            path.write_bytes(pcm)
            path.with_suffix(".json").write_text(json.dumps(times or even_words(spoken, len(pcm) / 2 / RATE)))
        used.update((path, path.with_suffix(".json")))
        return path.read_bytes(), json.loads(path.with_suffix(".json").read_text())

    takes = {(scene, key): take(spoken) for scene, _, lines in chapters for key, _, _, spoken in lines}
    pauses = [(p, (scene, key) in flexible) for scene, _, lines in chapters for key, p, _, _ in lines[1:]]  # from the first word to the last
    fixed = sum(p for p, free in pauses if not free)
    inside = sum(b - a for pcm, _ in takes.values() for a, b in quiet(pcm))
    voiced = sum(len(pcm) for pcm, _ in takes.values()) / 2 / RATE - inside
    factor = stretch(voice.get("silence", 0), voiced, inside, fixed, sum(p for p, free in pauses if free))
    gaps = told = 0.0
    for scene, tail, lines in chapters:
        t, cues, keys, heard, track = 0.0, [], {}, {}, bytearray()
        for key, pause, text, _ in lines:
            pcm, times = takes[scene, key]
            start = round(t + pause * (factor if (scene, key) in flexible else 1), 2)
            heard[key] = [[w, round(start + a, 2), round(start + b, 2)] for w, a, b in times]
            track.extend(b"\0\0" * (round(start * RATE) - len(track) // 2))
            track.extend(pcm)
            t = round(start + len(pcm) / 2 / RATE + 0.01, 2)
            cues.append([start, t, text])
            words += len(re.findall(r"[\w'’]+", text))
            keys[key] = [start, t]
        duration = round(t + max(tail, 0.2), 1)
        track.extend(b"\0\0" * (round(duration * RATE) - len(track) // 2))
        recording = work / f"{scene}.wav"
        if voice["engine"] == "none":
            recording.unlink(missing_ok=True)
        else:
            with wave.open(str(recording), "wb") as out:
                out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                out.writeframes(bytes(track))
        silent = quiet(track) or [[0.0, duration]]
        first, final = cues[0][0], cues[-1][1]
        gaps += sum(min(b, final) - max(a, first) for a, b in silent if b > first and a < final)
        told += final - first
        sheet = {"duration": duration, "lines": cues, "keys": keys, "words": heard, "pauses": silent, "senses": {k: senses[scene, k] for k in keys if (scene, k) in senses}}
        (project / f"{scene}.json").write_text(json.dumps(sheet, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        total += duration
        print(f"{scene}  {duration:.1f} s  " + "  ".join(f"{k} {a:.1f}" for k, (a, _) in keys.items()))
    for stale in set(cache.iterdir()) - used:
        stale.unlink()
    print(f"Total {total:.1f} s")
    if voice["engine"] != "none":
        print("\n".join(pace(words, gaps, told, chapters)))


if __name__ == "__main__":
    request = json.loads(sys.stdin.read())
    try:
        build(Path(request["project"]), request["settings"], Path(request["models"]))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Narration failed: {exc}")
