"""A soft jazz piano that accompanies an explanation. Original, synthesized, the same every time.

It reads the cue sheet, not a clock. Chords change where a sentence begins, a short phrase
may answer in a real pause, a question hangs on a suspended dominant and the last line
resolves. There is no beat, no loop and no quoted tune. Only NumPy is needed.
"""

import hashlib
import itertools

import numpy as np

RATE = 48_000
TOP = 2_200  # Hz. No partial above this, so the consonants stay clear.

# Rootless voicings in D, the key of the event chords. Pitch classes: the third and seventh, then colour.
CHORDS = {
    "I": (2, (6, 1, 4, 9)),  # Dmaj9
    "I6": (2, (6, 11, 4, 9)),  # D6/9, for endings
    "ii": (4, (7, 2, 6, 11)),  # Em9
    "iii": (6, (9, 4, 11, 1)),  # F#m11
    "IV": (7, (11, 6, 9, 2)),  # Gmaj9
    "V": (9, (7, 1, 6, 11)),  # A13
    "sus": (9, (7, 2, 6, 11)),  # A13sus4, for questions
    "vi": (11, (2, 9, 1, 6)),  # Bm9
}
WALKS = (("I", "vi", "ii", "IV", "iii", "vi", "IV", "ii"), ("I", "IV", "iii", "vi", "ii", "IV", "vi", "ii"), ("I", "iii", "IV", "ii", "vi", "IV", "ii", "iii"))
SCALE = (2, 4, 6, 9, 11)  # phrases use the D pentatonic, which every chord above accepts


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def note(midi, seconds, touch, rng):
    """One felted string group: slightly stretched partials, a double decay, a slow hammer."""
    t = np.arange(round(RATE * seconds)) / RATE
    f0 = 440 * 2 ** ((midi - 69) / 12)
    ring = 4.2 * 2 ** ((55 - midi) / 20)
    out = np.zeros(len(t))
    for n in range(1, 9):
        f = n * f0 * np.sqrt(1 + 0.00028 * n * n)
        if f > TOP:
            break
        weight = np.exp(-(n - 1) * (1.12 - 0.5 * touch)) * (1 - f / TOP) ** 0.5
        fade = ring / (1 + 0.55 * (n - 1))
        body = 0.72 * np.exp(-t / (0.22 * fade)) + 0.28 * np.exp(-t / fade)
        strings = sum(np.sin(2 * np.pi * f * d * t + p) for d, p in ((1, 0), (1.00035, rng.uniform(0.2, 0.9))))
        out += weight * body * strings / 2
    out *= ease(t / (0.030 - 0.014 * touch)) * ease((seconds - t) / min(0.45, seconds / 2))
    return touch * out


def room(dry, rng):
    """A small dark room: a second and a half, quieter than the strings, different in each ear."""
    n = round(1.5 * RATE)
    t = np.arange(n) / RATE
    size = 1 << int(np.ceil(np.log2(len(dry) + n)))
    freq = np.fft.rfftfreq(size, 1 / RATE)
    dark = 1 / (1 + (freq / 1100) ** 4)
    out = dry.copy()
    for side in range(2):
        echo = rng.standard_normal(n) * np.exp(-t / 0.27) * ease(t / 0.012)
        echo /= np.sqrt(np.sum(echo**2))
        wet = np.fft.irfft(np.fft.rfft(dry.mean(axis=1), size) * np.fft.rfft(echo, size) * dark, size)[: len(dry)]
        out[:, side] += 0.42 * wet
    return out


def voicing(chord, before, low=53, high=75, voices=4):
    """The placement of a chord that moves the hand least from the one before."""
    tones = CHORDS[chord][1][:voices]
    best = None
    for places in itertools.product(*[[p for p in range(low, high + 1) if p % 12 == tone] for tone in tones]):
        keys = sorted(places)
        steps = np.diff(keys)
        if min(steps, default=3) < 2 or sum(s < 3 for s in steps) > 1 or keys[-1] - keys[0] > 19:
            continue
        aim = before or (57, 62, 66, 71)
        move = sum(min(abs(k - b) for b in aim) for k in keys) + sum(min(abs(k - b) for k in keys) for b in aim)
        cost = (move + 0.5 * abs(np.mean(keys) - 64), keys)
        best = min(best or cost, cost)
    return tuple(best[1])


def plan(lines, duration, name="", last=True, busy=(), rests=()):
    """Notes as (start, midi, seconds, touch, part), from [start, end, text] lines.

    part is "chord" or "phrase". busy holds the onsets of the scene's own chords, which always
    win. rests holds (start, end) stretches that must stay silent.
    """
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big"))
    rests = [*rests, *[(a, b) for a, b, text in lines if text.lstrip().startswith("[")]]
    lines = [x for x in lines if not x[2].lstrip().startswith("[")]
    if not lines:
        return []
    walk, notes, hand, step = WALKS[rng.integers(len(WALKS))], [], None, 0
    high = 76

    def free(t, tail=0.0):
        near = any(b - 0.6 < t < b + 1.5 for b in busy)
        return 0 <= t < duration - 0.3 and not near and not any(a - 1.2 < t + tail and t < b + 0.3 for a, b in rests)

    def chord(t, which, seconds, touch, voices=4, root=False):
        nonlocal hand
        if not free(t):
            return
        hand = voicing(which, hand, voices=voices)
        keys = [38 + (CHORDS[which][0] - 2) % 12] if root else []
        for k in (*keys, *hand):
            hold = min(seconds, 2.2) if k < 53 and i < len(lines) - 1 else seconds  # a bass note leaves before the deep voice needs its place
            notes.append((t, k, min(hold, duration - t), touch * rng.uniform(0.86, 1.0), "chord"))
            t += rng.uniform(0.012, 0.042)  # a hand is never perfectly together

    for i, (start, end, text) in enumerate(lines):
        before = start - (lines[i - 1][1] if i else 0)
        after = (lines[i + 1][0] if i + 1 < len(lines) else duration) - end
        asks, final = text.rstrip(" \"'”’)").endswith("?"), i == len(lines) - 1
        came_from_question = i and lines[i - 1][2].rstrip(" \"'”’)").endswith("?")
        if asks:
            now = "sus"
        elif final and i:
            now = "V" if last else "ii"
        elif came_from_question:
            now = "I" if step % 2 else "vi"
        else:
            now, step = walk[step % len(walk)], step + 1
        # The chord lands in the breath before the sentence, so its attack covers no first word.
        lead = min(0.55 * before, 0.5) if before >= 0.3 else 0
        chord(max(0.1, start - lead), now, min(end - start + 1.0, 6.5), 0.62, voices=4 if i % 3 else 3, root=before >= 1.6)
        t, turn = start - lead + rng.uniform(1.9, 2.9), 0
        while end - t > 0.9:  # keep the harmony sounding under the sentence, never on a beat
            if free(t) and hand:
                for k in sorted(rng.choice(hand, 2 + turn % 2, replace=False)):
                    notes.append((t, int(k), min(5.0, duration - t), rng.uniform(0.42, 0.52), "chord"))
                    t += rng.uniform(0.015, 0.045)
            t, turn = t + rng.uniform(1.7, 3.1), turn + 1
        if final:
            if after >= 0.8:
                chord(end + 0.22, "I6" if last else "IV", min(after - 0.25, 7), 0.66, root=True)
                if after >= 2.4 and last:
                    for k, wait in ((76, 1.05), (81, 1.75)):
                        if free(end + wait):
                            notes.append((end + wait, k, min(3.5, duration - end - wait), 0.34, "phrase"))
            continue
        if after < 1.5:
            continue
        # A pause with room in it. Answer the line, and finish the phrase before the voice returns.
        room_left = min(after - 0.75, 4.2)
        count = int(np.clip(room_left / 0.85, 1, 4))
        t = end + 0.24
        if after >= 2.8:  # time to think: the same harmony once more, now in the open, and the phrase over it
            chord(t, now, after + 0.4, 0.6)
            t += rng.uniform(0.75, 1.1)
        for k in range(count):
            if t > end + room_left:
                break
            choices = [p for p in range(69, 86) if p % 12 in SCALE and 0 < abs(p - high) <= 5]
            up = asks if k == count - 1 else rng.random() < (0.62 if asks else 0.4)
            side = [p for p in choices if (p > high) == up] or choices
            high = int(rng.choice(side))
            if free(t, 0.4):
                notes.append((t, high, min(2.4, duration - t), rng.uniform(0.5, 0.66), "phrase"))
            t += rng.uniform(0.6, 1.15)  # speech rhythm, no pulse
    return sorted(notes)


def talking(duration, voice=None, rate=RATE):
    """True where the narrator is speaking, in steps of 10 ms. Breaths inside a phrase count as speech."""
    frames = int(np.ceil(duration * 100))
    on = np.zeros(frames, bool)
    if voice is None:
        return on
    hop = rate // 100
    level = np.sqrt(np.mean(voice[: len(voice) // hop * hop].reshape(-1, hop) ** 2, axis=1))
    loud = level > 0.06 * max(np.percentile(level, 95), 1e-9)
    on[: min(frames, len(loud))] = loud[:frames]
    edges = np.flatnonzero(np.diff(np.r_[False, on, False].astype(int)))
    for off, back in zip(edges[1::2], edges[2::2], strict=False):
        if back - off < 40:
            on[off:back] = True
    return on


def duck(on, high, low):
    """Gain for each 10 ms: a little down before a word arrives, up slowly once the voice has rested."""
    gain, g = np.empty(len(on)), low if on[:20].any() else high
    for i in range(len(on)):
        target = low if on[i : i + 22].any() else high
        g += (target - g) * (0.12 if target < g else 0.04)
        gain[i] = g
    return gain


def steady(x, amount=0.85):
    """Hold the piano near one level, so a fading chord does not leave a hole. Real silence stays silent."""
    hop = RATE // 20
    power = np.mean(x[: len(x) // hop * hop].reshape(-1, hop, 2) ** 2, axis=(1, 2))
    window = np.hanning(31)
    level = np.sqrt(np.convolve(np.pad(power, 15, mode="edge"), window / window.sum(), "valid"))
    usual = np.percentile(level[level > level.max() * 0.03], 60)
    gain = np.clip((usual / np.maximum(level, usual * 0.05)) ** amount, 0.5, 4)
    return x * np.interp(np.arange(len(x)) / hop, np.arange(len(gain)) + 0.5, gain)[:, None]


def accompany(lines, duration, name="", *, last=True, busy=(), rests=(), voice=None, voice_rate=RATE, level=-15.0, dip=0.3):
    """The finished stereo part, or None. level is dB relative to the speaking voice, dip how much softer it plays under it."""
    notes = plan(lines, duration, name, last, busy, rests)
    if not notes:
        return None
    rng = np.random.default_rng(7)
    out = np.zeros((round(duration * RATE), 2))
    for start, midi, seconds, touch, _ in notes:
        i = round(start * RATE)
        sound = note(midi, seconds, touch, rng)[: len(out) - i]
        place = np.clip((midi - 60) / 60, -0.3, 0.3)
        out[i : i + len(sound)] += sound[:, None] * np.sqrt([1 - place, 1 + place])
    out = steady(room(out, rng))
    frame = RATE // 10
    power = np.mean(out[: len(out) // frame * frame].reshape(-1, frame, 2) ** 2, axis=(1, 2))
    out /= np.sqrt(np.percentile(power[power > power.max() * 1e-3], 75))
    speech = 0.14
    if voice is not None:
        on = talking(duration, voice, voice_rate)
        hop = voice_rate // 100
        level_now = np.mean(voice[: len(voice) // hop * hop].reshape(-1, hop) ** 2, axis=1)
        both = min(len(on), len(level_now))
        speech = np.sqrt(np.mean(level_now[:both][on[:both]])) if on[:both].any() else speech
        gain = duck(on, 10 ** (level / 20), (1 - dip) * 10 ** (level / 20))
    else:
        gain = np.full(int(np.ceil(duration * 100)), 10 ** (level / 20))
    for a, b in rests:  # nothing may ring into a demonstration of sound
        x = np.arange(len(gain)) / 100
        gain = gain * np.clip(np.maximum((a - 0.1 - x) / 0.8, (x - b) / 0.5), 0, 1)
    out *= speech * np.interp(np.arange(len(out)) / RATE, np.arange(len(gain)) / 100, gain)[:, None]
    return out.astype(np.float32)
