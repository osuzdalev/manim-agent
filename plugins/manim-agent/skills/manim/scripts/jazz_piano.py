"""A soft jazz piano that says what the scene says. Original, synthesized, the same every time.

The picture decides when it plays and which way it goes: down when something shrinks, up when
it grows or speeds up, up and back when it goes round. The sound layer decides how it feels:
tense is minor, dissonant and low, bright is major and higher, open hangs unresolved. Only NumPy is needed.
"""

import hashlib
import itertools

import numpy as np

RATE = 48_000
TOP = 2_200  # Hz. No partial above this, so the consonants stay clear.

CEILING = 71  # B4. Nothing is played above it. Richness goes downwards and inwards.

# Root, then the right hand in semitones above it: third, seventh and two colours.
SHAPES = {"maj9": (4, 11, 2, 7), "69": (4, 9, 2, 7), "maj#11": (4, 11, 6, 2), "m9": (3, 10, 2, 7), "m11": (3, 10, 5, 2), "m6": (3, 9, 2, 7),
          "m7b5": (3, 10, 6, 5), "9sus": (5, 10, 2, 7), "13": (4, 10, 9, 2), "9": (4, 10, 2, 7), "7b9": (4, 10, 1, 7), "7#5": (4, 10, 8, 2), "9#11": (4, 10, 6, 2),
          "mM7": (3, 11, 2, 7), "7#9": (4, 10, 3, 7), "dim7": (3, 6, 9, 2)}  # fmt: skip
ROOTS = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}
FEELS = ("plain", "tense", "bright", "open")
WAYS = ("steady", "up", "down", "circle")

# Progressions around D major by what they mean, then by the way they go. In "up" and "down" the
# bass and the whole hand climb or descend with every chord. A "circle" climbs and comes home.
PHRASES = {
    "plain": {
        "steady": ("E.m9 A.13 D.maj9", "G.m9 C.13 D.69", "F#.m11 B.7b9 E.m9", "A.m9 D.13 G.maj9", "D.maj9 B.7#5 E.m9 A.13", "G.maj9 F#.m11 B.m9 E.m11", "B.m9 G.maj9 E.m9 A.9sus", "E.m11 Eb.9#11 D.maj#11"),
        "up": ("D.69 E.m9 F#.m11 G.maj9", "G.maj9 A.13 B.m11 D.maj9", "E.m11 F#.m11 G.maj#11 A.13", "A.9sus B.m9 D.maj9 E.13"),
        "down": ("G.maj9 F#.m11 E.m9 D.69", "D.maj9 C.maj#11 B.m9 A.9sus", "B.m9 A.9sus G.maj9 F#.m11", "A.13 G.maj9 F.maj#11 E.m11"),
        "circle": ("D.69 E.m9 F#.m11 G.maj9 F#.m11 E.m9 D.maj9", "G.maj9 A.9sus B.m9 D.maj9 B.m9 A.13 G.maj9"),
    },
    "tense": {
        "steady": ("B.mM7 G#.m7b5", "E.m6 F#.7#9", "B.m9 C.9#11", "G.m6 F#.7#5", "E.m9 Bb.9#11", "G#.dim7 G.m6", "B.m11 F#.7b9"),
        "up": ("B.m9 C.9#11 C#.m7b5 D.dim7", "E.m9 F#.7#9 G.m6 G#.dim7", "G.m6 G#.m7b5 Bb.9#11 B.mM7"),
        "down": ("B.m9 Bb.9#11 G#.m7b5 G.m6", "E.m9 Eb.9#11 C#.m7b5 B.mM7", "G.m6 F#.7#9 E.m6 Eb.dim7"),
        "circle": ("B.m9 C#.m7b5 D.dim7 E.m6 D.dim7 C#.m7b5 B.mM7", "E.m9 F#.7#5 G.m6 G#.dim7 G.m6 F#.7#9 E.m6"),
    },
    "bright": {
        "steady": ("A.13 D.maj9", "G.maj9 A.13 D.69", "Bb.maj9 C.maj9 D.maj9", "E.13 A.13 D.maj#11", "G.maj#11 D.69"),
        "up": ("G.maj9 A.13 D.maj9", "Bb.maj9 C.maj9 D.maj9", "D.69 E.13 G.maj9 A.13", "A.13 D.maj9 E.9 G.maj#11"),
        "down": ("A.13 G.maj9 D.69", "D.maj9 C.maj9 G.maj9", "G.maj#11 E.9 D.maj9"),
        "circle": ("D.69 E.9 G.maj9 A.13 G.maj9 E.13 D.maj9", "G.maj9 A.13 C.maj9 D.maj9 C.maj9 A.13 G.maj9"),
    },
    "open": {"steady": ("E.m9 A.9sus", "B.m9 E.13", "G.maj9 G#.m7b5", "D.maj9 A.7b9", "F#.m11 B.9sus")},
}
HEIGHT = {"plain": 60, "tense": 57, "bright": 64, "open": 61}  # where the right hand sits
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


def bass(root, before=None, way=0, height=60):
    """The low root: next to the last one, or strictly beyond it when the line has to travel."""
    lows = [k for k in range(30, 53) if k % 12 == ROOTS[root]]
    if way and before is not None:
        return min([k for k in lows if (k - before) * way > 0] or lows, key=lambda k: abs(k - before))
    aim = before if before is not None else 38 + (height - 60) // 2 - 5 * way
    return min(lows, key=lambda k: abs(k - aim))


def hands(chord, low):
    """Every comfortable way to play a chord over this root: a fifth or tenth below, four notes above."""
    root, shape = chord.split(".")
    shape = SHAPES[shape]
    second = low + (7 if 6 not in shape or 11 in shape else 10)  # a flat fifth has no perfect one below it
    out = []
    for places in itertools.product(*[[k for k in range(max(50, second + 1), CEILING + 1) if k % 12 == (ROOTS[root] + tone) % 12] for tone in shape]):
        keys = sorted(places)
        steps = np.diff(keys)
        if min(steps) >= 1 and sum(x < 3 for x in steps) <= 2 and steps[-1] >= 2 and keys[-1] - keys[0] <= 17:
            out.append((low, second, *keys))
    return out


def effort(a, b):
    """How far the right hand has to move between two chords."""
    a, b = a[2:], b[2:]
    return 0.4 * (sum(min(abs(k - q) for q in a) for k in b) + sum(min(abs(k - q) for k in b) for q in a))


def voicing(chord, before=None, height=60):
    """One chord near a height, reached with the least movement."""
    low = bass(chord.split(".")[0], before and before[0], 0, height)
    return min(hands(chord, low), key=lambda h: (1.2 * abs(np.mean(h[2:]) - height) + (effort(before, h) if before else 0), h))


def path(chords, way, height, before=None):
    """Hands for a whole progression. Up, down and circle are planned as one line, so the top note and
    the bass really travel that way from the first chord to the last."""
    n = len(chords)
    if way == "steady" or n < 2:
        out = []
        for chord in chords:
            out.append(voicing(chord, out[-1] if out else before, height))
        return out
    peak = n // 2 if way == "circle" else n - 1
    signs = [1 if way != "down" and i <= peak else -1 for i in range(1, n)]
    turns = [sum(signs[:i]) for i in range(n)]
    lifts = [-6 + 11 * (t - min(turns)) / max(max(turns) - min(turns), 1) for t in turns]
    lows = [bass(chords[0].split(".")[0], None, signs[0], height)]
    for chord, sign in zip(chords[1:], signs, strict=True):
        lows.append(bass(chord.split(".")[0], lows[-1], sign))
    best = {h: (abs(np.mean(h[2:]) - height - lifts[0]), (h,)) for h in hands(chords[0], lows[0])}
    for chord, low, sign, lift in zip(chords[1:], lows[1:], signs, lifts[1:], strict=True):
        after = {}
        for h in hands(chord, low):
            ways = [(cost + effort(old, h), line) for old, (cost, line) in best.items() if (h[-1] - old[-1]) * sign > 0]
            if ways:
                cost, line = min(ways)
                after[h] = (cost + abs(np.mean(h[2:]) - height - lift), (*line, h))
        best = after
    return list(min(best.values())[1])


def arrival(kind, start, end):
    """When the eye notices it: a little into a fade, and just before a movement has settled."""
    span = end - start
    return end - min(0.12 * span, 0.2) if kind in ("move", "grow", "shrink", "run") else start + min(0.25 * span, 0.5)


def gestures(events):
    """Join what happens in one play call, with how much of a moment it is and which way it goes."""
    groups = {}
    for e in events:
        groups.setdefault(e["play"], []).append(e)
    for play in sorted(groups):
        items = groups[play]
        weight = {k: sum(e["size"] * (1 + abs(e.get("far", 0)) / 3) * (0.1 if e["text"] else 1) for e in items if e["kind"] == k) for k in KINDS}
        kind = max(("move", "grow", "shrink", "run", "appear"), key=lambda k: weight[k] * (1 if k == "appear" else 1.6))
        kind = kind if weight[kind] else "appear"  # a change of colour, or an exit
        lead = [e for e in items if e["kind"] == kind] or items
        slow = [e for e in lead if e.get("drawn") and e["end"] - e["start"] > 1.2]
        said = next((e["chord"] for e in items if e.get("chord")), None)
        way = said if said in WAYS else next((e["way"] for e in lead if e.get("way")), {"grow": "up", "shrink": "down"}.get(kind, "steady"))
        most = max(KINDS, key=lambda k: (sum(e["size"] for e in items if e["kind"] == k), k == kind))
        yield {"saw": most if not weight[kind] or most == "leave" else kind, "items": sorted(slow or lead, key=lambda e: e["start"]), "kind": "run" if slow and kind == "appear" else kind, "way": way, "named": bool(said), "play": play, "feel": next((e["feel"] for e in items if e.get("feel")), None),
               "chords": next((e["chords"] for e in items if e.get("chords")), None),
               "size": weight[kind] * (1 if kind == "appear" else 1.6) + 0.3 * weight["accent"], "x": float(np.mean([e["x"] for e in lead]))}  # fmt: skip


def moments(events, duration, curtain=None, density=0.5):
    """The gestures worth a sound: those the scene names, then the largest others, up to density of them all."""
    found = list(gestures(events))
    end = curtain if curtain is not None else duration
    for g in found:
        g["on"] = min(arrival(g["kind"], e["start"], e["end"]) for e in g["items"]) if g["kind"] == "appear" else min(e["start"] for e in g["items"])
        g["land"] = max(arrival(g["kind"], e["start"], e["end"]) for e in g["items"])
    able = [g for g in found if end - g["land"] > 1.5]  # a chord needs time to ring before the picture goes
    chosen = [g for g in able if g["named"]]
    for g in sorted((g for g in able if not g["named"] and g["size"] > 0.002), key=lambda g: -g["size"]):
        if len(chosen) < int(np.ceil(density * len(found))) and all(g["on"] - o["land"] > 1.1 or o["on"] - g["land"] > 1.1 for o in chosen):
            chosen.append(g)
    return sorted(chosen, key=lambda g: g["on"])


def feel_at(t, feels):
    """The feeling in force: that of the last decision before this moment."""
    return next((feel for start, feel in sorted(feels, reverse=True) if start <= t + 0.05), "plain")


def plan(events, duration, name="", last=True, lines=(), busy=(), rests=(), curtain=None, order=0, feels=(), density=0.5):
    """Notes as (start, midi, seconds, touch, x, chord, feel, way) for the moments of one scene.

    busy holds the onsets of the scene's own chords, which always win. rests holds
    (start, end) stretches that must stay silent. curtain is when the picture starts to fade.
    order is the scene's place in the film, so that neighbours use different progressions.
    feels holds (start, feeling) for the decisions made so far. What is not decided follows the last one.
    """
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big"))
    rests = [*rests, *[(a, b) for a, b, text in lines if text.lstrip().startswith("[")]]
    notes, changes, used, hand, waiting, climate = [], [], [], None, [], None

    def phrase(feel, way):
        """A progression with this meaning that was not heard lately."""
        ways = PHRASES[feel] if way in PHRASES[feel] else PHRASES["plain"]
        mine = ways[way][order % 2 :: 2]
        fresh = [x for x in mine if x not in used] or [x for x in ways[way] if x not in used[-2:]] or mine
        used.append(fresh[rng.integers(len(fresh))])
        return used[-1].split()

    def strike(t, keys, chord, touch, x, feel, way, times=None):
        nonlocal hand
        if any(-0.4 < t - b < 1.5 for b in busy) or any(a - 1 < t < b for a, b in rests):
            return
        hand = keys if len(keys) == 6 else hand
        changes.append((t, chord))
        roll = rng.choice((0.012, 0.022, 0.050))  # together, almost together, or gently rolled from below
        for n, key in enumerate(keys):
            notes.append((times[n] if times else t, key, touch * (0.82 if key < 50 else 1) * rng.uniform(0.92, 1.0), x, chord, feel, way))
            t += roll * rng.uniform(0.7, 1.3)

    chosen = moments(events, duration, curtain, density)
    for i, g in enumerate(chosen):
        final = last and i == len(chosen) - 1
        start, land, way, x = g["on"], g["land"], g["way"], g["x"]
        feel = feel_at(start, feels)
        feel = g["feel"] or ("bright" if final and feel == "plain" else feel)
        if feel != climate:
            waiting, climate = [], feel
        height, travels = HEIGHT[feel], g["kind"] != "appear"
        if (way != "steady" or g["chords"] and len(g["chords"]) > 1) and not travels:  # a direction needs a few chords, even for something that is simply there
            travels, land = True, max(land, start + (2.4 if way == "circle" else 1.3))
        if g["chords"] or travels and (g["named"] or way != "steady"):
            chords = g["chords"] or phrase(feel, way)
            if final and way in ("steady", "up") and not g["chords"]:
                chords = [*chords[:-1], "D.maj9" if way == "up" else "D.69"]
            start = start + 0.12 if g["kind"] != "appear" else start
            room = max(3 if way != "steady" else 2, 1 + int((land - start) / 0.42))
            picks = [round(q) for q in np.linspace(0, len(chords) - 1, min(room, len(chords)))]
            chords = chords if g["chords"] else [chords[q] for q in picks]
            for n, (chord, keys) in enumerate(zip(chords, path(chords, way, height, hand), strict=True)):
                here = n == len(chords) - 1
                strike(land if here else start + (land - start) * n / (len(chords) - 1), keys, chord, 0.62 if here else 0.5, g["items"][-1 if here else 0]["x"], feel, way)
            waiting = []
            continue
        waiting = waiting or phrase(feel, "steady")
        chord = "D.69" if final else waiting.pop(0)
        keys = voicing(chord, hand, height + (2 if final else 0))
        at = land if travels else start
        if not g["named"]:  # the smaller half: the same harmony with a lighter hand
            strike(at, (keys[0], *keys[3:]) if i % 2 else keys[2:], chord, 0.44, x, feel, way)
            hand = keys
            continue
        onsets = sorted({round(arrival("appear", e["start"], e["end"]), 2) for e in g["items"]})
        spread = [onsets[round(q)] for q in np.linspace(0, len(onsets) - 1, 6)] if len(onsets) >= 3 and onsets[-1] - onsets[0] > 0.6 else None
        strike(at, keys, chord, 0.6, x, feel, way, spread)  # what gathers piece by piece gathers its chord from the bass up
    out = []
    for t, key, touch, x, chord, feel, way in sorted(notes):
        lift = next((c for c, new in sorted(changes) if c > t + 0.3 and new != chord), duration)
        out.append((float(t), int(key), float(min(lift - t + 0.4, 9.0, duration - t)), float(touch), x, chord, feel, way))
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


def accompany(events, duration, name="", *, lines=(), last=True, busy=(), rests=(), curtain=None, order=0, feels=(), density=0.5, voice=None, voice_rate=RATE, level=-15.0, dip=0.3):
    """The finished stereo part, or None. level is dB relative to the speaking voice, dip how much softer it plays under it."""
    notes = plan(events, duration, name, last, lines, busy, rests, curtain, order, feels, density)
    if not notes:
        return None
    rng = np.random.default_rng(7)
    out = np.zeros((round(duration * RATE), 2))
    for start, midi, seconds, touch, x, *_ in notes:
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
