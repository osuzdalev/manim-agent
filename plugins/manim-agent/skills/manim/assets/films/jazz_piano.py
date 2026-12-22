"""A soft jazz piano for the moments that matter. Original, synthesized, the same every time.

It plays when the picture makes a real move, and is silent about the rest. The scene names
those moments, or the largest few are chosen for it. Together they walk through jazz
progressions, low and full, and the last chord fades with the picture. Only NumPy is needed.
"""

import hashlib
import itertools

import numpy as np

RATE = 48_000
TOP = 2_200  # Hz. No partial above this, so the consonants stay clear.

CEILING = 71  # B4. Nothing is played above it. Richness goes downwards and inwards.

# Root, then the right hand in semitones above it: third, seventh and two colours.
SHAPES = {"maj9": (4, 11, 2, 7), "69": (4, 9, 2, 7), "maj#11": (4, 11, 6, 2), "m9": (3, 10, 2, 7), "m11": (3, 10, 5, 2), "m6": (3, 9, 2, 7),
          "m7b5": (3, 10, 6, 5), "9sus": (5, 10, 2, 7), "13": (4, 10, 9, 2), "9": (4, 10, 2, 7), "7b9": (4, 10, 1, 7), "7#5": (4, 10, 8, 2), "9#11": (4, 10, 6, 2)}  # fmt: skip
ROOTS = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}

# Progressions around D major, by what they are good for. A movement plays one through and lands on its end.
# Separate events take the chords of one in turn, so they still belong together.
PHRASES = {
    "move": ("E.m9 A.13 D.maj9", "E.m11 Eb.9#11 D.maj#11", "G.m9 C.13 D.69", "F#.m11 B.7b9 E.m9", "A.m9 D.13 G.maj9", "C#.m7b5 F#.7#5 B.m9",
             "B.m11 E.13 A.9sus", "G.maj9 G.m6 F#.m11", "E.m9 F#.7#5 B.m11", "D.maj9 B.7#5 E.m9 A.13"),
    "grow": ("E.m9 F#.m11 G.maj#11", "D.maj9 E.m11 F#.m11 G.maj9", "G.m9 A.9sus B.m11", "Bb.maj#11 C.maj9 D.maj9", "B.m9 C#.m7b5 D.maj#11"),
    "shrink": ("B.m9 Bb.maj#11 A.9sus", "G.maj9 F#.m11 E.m9", "D.maj9 C.9#11 B.m11", "G#.m7b5 G.m6 F#.m11", "F#.m11 F.maj#11 E.m11"),
    "appear": ("D.maj9 G.maj#11 B.m11", "G.maj9 F#.m11 B.m9 E.m11", "B.m9 G.maj9 E.m9 A.9sus", "D.69 A.m9 G.maj9 G.m6", "E.m11 A.9sus D.maj#11", "Bb.maj#11 G.maj9 D.maj9"),
    "ask": ("E.m9 A.9sus", "B.m9 E.13", "G.maj9 G#.m7b5", "D.maj9 A.7b9"),
    "home": ("G.maj9 G.m6 D.69", "E.m11 Eb.9#11 D.69", "Bb.maj#11 A.9sus D.69"),
}
KINDS = ("appear", "leave", "move", "grow", "shrink", "run", "change", "accent")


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


def voicing(chord, before=None):
    """Two hands. A low root with a fifth or tenth, and a right hand that moves as little as it can."""
    root, shape = chord.split(".")
    base = ROOTS[root]
    low = next(k for k in range(33, 45) if k % 12 == base)  # A1 to G#2
    shape = SHAPES[shape]
    second = low + (7 if 6 not in shape or 11 in shape else 10)  # a flat fifth has no perfect one below it
    best = None
    for places in itertools.product(*[[k for k in range(max(50, second + 3), CEILING + 1) if k % 12 == (base + tone) % 12] for tone in shape]):
        keys = sorted(places)
        steps = np.diff(keys)
        if min(steps) < 1 or sum(x < 3 for x in steps) > 2 or steps[-1] < 2 or keys[-1] - keys[0] > 17:
            continue
        aim = before[2:] if before else (54, 59, 64, 68)
        move = sum(min(abs(k - b) for b in aim) for k in keys) + sum(min(abs(k - b) for k in keys) for b in aim)
        best = min(best or (1e9, []), (move + 0.4 * abs(np.mean(keys) - 60), keys))
    return (low, second, *best[1])


def arrival(kind, start, end):
    """When the eye notices it: a little into a fade, and just before a movement has settled."""
    span = end - start
    return end - min(0.12 * span, 0.2) if kind in ("move", "grow", "shrink", "run") else start + min(0.25 * span, 0.5)


def gestures(events):
    """Join what happens in one play call, with how much of a moment it is. A label, a tick or an exit is none."""
    groups = {}
    for e in events:
        groups.setdefault(e["play"], []).append(e)
    for play in sorted(groups):
        items = groups[play]
        weight = {k: sum(e["size"] * (1 + abs(e.get("far", 0)) / 3) for e in items if e["kind"] == k and not e["text"]) for k in KINDS}
        kind = max(("move", "grow", "shrink", "run", "appear"), key=lambda k: weight[k] * (1 if k == "appear" else 1.6))
        kind = kind if weight[kind] else "appear"  # a change of colour, or words: one chord
        lead = [e for e in items if e["kind"] == kind] or items
        slow = [e for e in lead if e.get("drawn") and e["end"] - e["start"] > 1.2]
        yield {"items": sorted(slow or lead, key=lambda e: e["start"]), "kind": "run" if slow and kind == "appear" else kind, "asked": any(e.get("chord") for e in items),
               "size": weight[kind] * (1 if kind == "appear" else 1.6), "x": float(np.mean([e["x"] for e in lead]))}  # fmt: skip


def moments(events, duration, curtain=None):
    """The gestures worth a sound. If the scene names any, only those. Otherwise the largest, never close together."""
    found = list(gestures(events))
    named = [g for g in found if g["asked"]]
    end = curtain if curtain is not None else duration
    for g in found:
        g["on"] = min(arrival(g["kind"], e["start"], e["end"]) for e in g["items"]) if g["kind"] == "appear" else min(e["start"] for e in g["items"])
        g["land"] = max(arrival(g["kind"], e["start"], e["end"]) for e in g["items"])
    if named:
        chosen = named
    else:
        chosen = []
        for g in sorted((g for g in found if g["size"] > 0.02), key=lambda g: -g["size"]):
            if len(chosen) < max(1, round(duration / 9)) and all(g["on"] - o["land"] > 4 or o["on"] - g["land"] > 4 for o in chosen):
                chosen.append(g)
    return sorted((g for g in chosen if end - g["land"] > 1.5), key=lambda g: g["on"])  # a chord needs time to ring before the picture goes


def plan(events, duration, name="", last=True, lines=(), busy=(), rests=(), curtain=None, order=0):
    """Notes as (start, midi, seconds, touch, x, chord) for the moments of one scene.

    busy holds the onsets of the scene's own chords, which always win. rests holds
    (start, end) stretches that must stay silent. curtain is when the picture starts to fade.
    order is the scene's place in the film, so that neighbours use different progressions.
    """
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big"))
    asks = [(a, b) for a, b, text in lines if text.rstrip(" \"'”’)").endswith("?")]
    rests = [*rests, *[(a, b) for a, b, text in lines if text.lstrip().startswith("[")]]
    notes, changes, used, hand, waiting = [], [], [], None, []

    def phrase(kind):
        """A progression not heard lately, starting where the hand already is."""
        mine = PHRASES[kind][order % 2 :: 2]
        fresh = [x for x in mine if x not in used] or [x for x in PHRASES[kind] if x not in used[-3:]] or mine
        cost = lambda x: (sum(abs(a - b) for a, b in zip(voicing(x.split()[0], hand), hand, strict=True)) if hand else 0) + rng.uniform(0, 14)  # noqa: E731
        used.append(min(fresh, key=cost))
        return used[-1].split()

    def play(t, chord, touch, x, times=None):
        nonlocal hand
        if any(-0.4 < t - b < 1.5 for b in busy) or any(a - 1 < t < b for a, b in rests):
            return
        hand = voicing(chord, hand)
        changes.append(t)
        roll = rng.choice((0.012, 0.022, 0.055))  # together, almost together, or gently rolled from below
        for n, key in enumerate(hand):
            when = times[n] if times else t
            notes.append((when, key, touch * (0.82 if n < 2 else 1) * rng.uniform(0.92, 1.0), x, chord))
            t += roll * rng.uniform(0.7, 1.3)

    chosen = moments(events, duration, curtain)
    for i, g in enumerate(chosen):
        final = last and i == len(chosen) - 1
        asking = any(a <= g["on"] <= b + 0.5 for a, b in asks)
        if g["kind"] != "appear":  # play the progression through the movement and arrive with it
            chords = phrase("home" if final else "ask" if asking else g["kind"] if g["kind"] in ("grow", "shrink") else "move")
            start, land = g["on"] + 0.12, g["land"]
            chords = chords[-max(2, min(len(chords), 1 + int((land - start) / 0.62))) :]
            for n, chord in enumerate(chords):
                here = n == len(chords) - 1
                play(land if here else start + (land - start) * n / (len(chords) - 1), chord, 0.62 if here else 0.46, g["items"][-1 if here else 0]["x"])
            waiting = []
            continue
        if final:
            chord = "D.69"
        elif asking:
            chord = phrase("ask")[-1]
            waiting = []
        else:
            waiting = waiting or phrase("appear")
            chord = waiting.pop(0)
        onsets = sorted({round(arrival("appear", e["start"], e["end"]), 2) for e in g["items"]})
        span = onsets[-1] - onsets[0]
        spread = [onsets[round(q)] for q in np.linspace(0, len(onsets) - 1, 6)] if len(onsets) >= 3 and span > 0.6 else None
        play(onsets[0], chord, 0.6, g["x"], spread)  # what gathers piece by piece gathers its chord from the bass up
    out = []
    for t, key, touch, x, chord in sorted(notes):
        lift = next((c for c in changes if c > t + 0.3 and not any(n[4] == chord and abs(n[0] - c) < 0.01 for n in notes)), duration)
        out.append((float(t), int(key), float(min(lift - t + 0.4, 9.0, duration - t)), float(touch), x, chord))
    return out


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


def steady(x, amount=0.4):
    """Hold the piano near one level, so a fading chord does not leave a hole. Real silence stays silent."""
    hop = RATE // 20
    power = np.mean(x[: len(x) // hop * hop].reshape(-1, hop, 2) ** 2, axis=(1, 2))
    window = np.hanning(31)
    level = np.sqrt(np.convolve(np.pad(power, 15, mode="edge"), window / window.sum(), "valid"))
    usual = np.percentile(level[level > level.max() * 0.03], 60)
    gain = np.clip((usual / np.maximum(level, usual * 0.05)) ** amount, 0.5, 2.5)
    return x * np.interp(np.arange(len(x)) / hop, np.arange(len(gain)) + 0.5, gain)[:, None]


def accompany(events, duration, name="", *, lines=(), last=True, busy=(), rests=(), curtain=None, order=0, voice=None, voice_rate=RATE, level=-15.0, dip=0.3):
    """The finished stereo part, or None. level is dB relative to the speaking voice, dip how much softer it plays under it."""
    notes = plan(events, duration, name, last, lines, busy, rests, curtain, order)
    if not notes:
        return None
    rng = np.random.default_rng(7)
    out = np.zeros((round(duration * RATE), 2))
    for start, midi, seconds, touch, x, _ in notes:
        i = round(start * RATE)
        sound = note(midi, seconds, touch, rng)[: len(out) - i]
        place = np.clip(x / 14, -0.45, 0.45)  # it sounds from where it happens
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
    if curtain is not None:  # the sound leaves with the picture
        x = np.arange(len(gain)) / 100
        gain = gain * np.cos(np.pi / 2 * ease((x - curtain + 0.5) / (duration - 0.1 - curtain + 0.5))) ** 2
    out *= speech * np.interp(np.arange(len(out)) / RATE, np.arange(len(gain)) / 100, gain)[:, None]
    return out.astype(np.float32)
