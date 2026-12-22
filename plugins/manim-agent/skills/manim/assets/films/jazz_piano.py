"""A soft jazz piano that plays what the picture does. Original, synthesized, the same every time.

No note sounds unless something on screen appears, leaves, moves, changes or is pointed at.
The kind of event chooses the gesture, its place chooses the side, and a larger event moves
the harmony on. Between events the last chord simply rings. Only NumPy is needed.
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


def arrival(kind, start, end):
    """When the eye notices it: a little into a fade, and just before a movement has settled."""
    span = end - start
    return end - min(0.12 * span, 0.2) if kind in ("move", "grow", "shrink", "run") else start + min(0.25 * span, 0.5)


def gestures(events):
    """Join what happens in one play call. Items that land one after another stay separate onsets."""
    groups = {}
    for e in events:
        groups.setdefault(e["play"], []).append(e)
    for play in sorted(groups):
        items = groups[play]
        kinds = {k: [e for e in items if e["kind"] == k] for k in KINDS}
        turn = bool(kinds["leave"]) and bool(kinds["appear"])
        weight = lambda k: sum(e["size"] for e in kinds[k])  # noqa: E731 - the largest thing that moves decides
        moving = [e for k in sorted(("shrink", "grow", "move", "run"), key=weight, reverse=True) for e in kinds[k]]
        lead = moving or kinds["appear"] or kinds["leave"] or kinds["accent"] or kinds["change"]
        yield {"items": sorted(lead, key=lambda e: e["start"]), "kind": lead[0]["kind"], "turn": turn, "size": sum(e["size"] for e in lead),
               "text": all(e["text"] for e in lead), "x": float(np.mean([e["x"] for e in lead]))}  # fmt: skip


def plan(events, duration, name="", last=True, lines=(), busy=(), rests=()):
    """Notes as (start, midi, seconds, touch, x, why) for the visual events of one scene.

    busy holds the onsets of the scene's own chords, which always win. rests holds
    (start, end) stretches that must stay silent. why names the event behind each note.
    """
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big"))
    walk, notes, changes = WALKS[rng.integers(len(WALKS))], [], []
    hand, now, step, latest, asked = None, "I", 0, -9.0, False
    asks = [(a, b) for a, b, text in lines if text.rstrip(" \"'”’)").endswith("?")]
    rests = [*rests, *[(a, b) for a, b, text in lines if text.lstrip().startswith("[")]]

    def add(t, key, touch, x, why):
        own = any(-0.35 < t - b < 0.9 for b in busy)
        if 0 <= t < duration - 0.1 and not own and not any(a - 0.8 < t < b for a, b in rests):
            notes.append([t, int(key), touch * rng.uniform(0.9, 1.0), x, why])

    def turn_to(t, shift=0, which=None):
        """Move the harmony on, with the smallest movement of the hand."""
        nonlocal hand, now, step, asked
        if which is None:
            asking = any(a <= t <= b + 0.6 for a, b in asks)
            which = "sus" if asking and not asked else "I" if asked and not asking else walk[step % len(walk)]
            step, asked = step + (which not in ("sus",)), asking
        now = which
        hand = voicing(which, hand, 53 + shift, 75 + shift)
        changes.append(t)

    def strike(t, keys, touch, x, why):
        for k in keys:  # a hand is never perfectly together
            add(t, k, touch, x, why)
            t += rng.uniform(0.010, 0.034)

    moments = list(gestures(events))
    for i, g in enumerate(moments):
        items, kind, x, final = g["items"], g["kind"], g["x"], i == len(moments) - 1
        slow = [e for e in items if e.get("drawn") and e["end"] - e["start"] > 1.2]
        if kind == "appear" and slow:  # a long line being drawn is a movement
            items, kind = slow, "run"
        first = arrival(kind, items[0]["start"], items[0]["end"])
        onsets = sorted({round(arrival(kind, e["start"], e["end"]), 2) for e in items})
        small = g["text"] and g["size"] < 0.05 or g["size"] < 0.012
        if hand is None:
            turn_to(max(0, first), which="I")
        if final and kind == "leave":  # the curtain: home at the end of the film, open before another scene
            turn_to(first, which="I6" if last else "IV")
            strike(first, [38, *hand] if last else hand, 0.6, 0, "the scene ends")
        elif kind == "leave":  # what goes away falls, quietly
            strike(first, [hand[2]], 0.36, x, "leave")
            add(first + 0.17, hand[0], 0.32, x, "leave")
        elif kind in ("move", "grow", "shrink", "run"):
            # Leave on the old chord, step along with the movement, land on a new one.
            start, end = min(e["start"] for e in items), max(e["end"] for e in items)
            land = arrival(kind, start, end)
            before = hand
            if start + 0.12 - latest > 0.25:
                strike(start + 0.12, before[:2] if small else before[:3], 0.44, items[0]["x"], kind)
            rise = {"grow": 1, "shrink": -1}.get(kind, np.sign(items[0].get("rise", 0)))
            turn_to(land, shift=int(3 * rise))
            steps = min(int((land - start - 0.5) / 0.42), 4)
            path = sorted({*before, *hand}, reverse=rise < 0)
            for n in range(steps):
                u = (n + 1) / (steps + 1)
                when = u if kind == "run" else 0.5 + np.sign(u - 0.5) * 0.5 * abs(2 * u - 1) ** 0.72  # the ease of the picture
                add(start + when * (land - start), path[min(int(u * len(path)), len(path) - 1)], 0.36, x, kind)
            strike(land, hand[:3] if small else hand, 0.62, items[-1]["x"], f"{kind} arrives")
            latest = land
            continue
        elif kind == "accent":
            if first - latest > 0.25:
                add(first, max(hand) + (12 if max(hand) < 70 else 0), 0.4, x, "accent")
        elif kind == "change":
            strike(first, hand[1:3], 0.38, x, "change")
        elif len(onsets) > 1:  # things arriving one by one: the chord is built from them
            if not small or g["turn"]:
                turn_to(onsets[0])
            keys = sorted({*hand, *[k + 12 for k in hand if k + 12 <= 84]})  # upwards, whatever the count
            picked = onsets if len(onsets) <= len(keys) else [onsets[round(q)] for q in np.linspace(0, len(onsets) - 1, len(keys))]
            for t, k in zip(picked, keys, strict=False):
                near = min(items, key=lambda e: abs(arrival(kind, e["start"], e["end"]) - t))
                add(t, k, 0.5, near["x"], "appear, one by one")
            latest = picked[-1]
            continue
        elif small and not g["turn"]:  # a label or a tick joins the chord that is already there
            free = [k for k in (*hand, *[h + 12 for h in hand]) if k > 60 and k not in {n[1] for n in notes[-3:]}] or [max(hand)]
            first = max(first, min(latest + 0.3, max(e["end"] for e in items)))  # after a bigger event, not lost in it
            if first - latest > 0.1:
                strike(first, free[: 1 + (len(items) > 1)], 0.44, x, "appear, small")
        else:
            turn_to(first)
            strike(first, hand, 0.62, x, "transition" if g["turn"] else "appear")
        latest = first
    # A note rings until the harmony moves on, then the pedal lifts.
    out = []
    for t, key, touch, x, why in sorted(notes):
        lift = next((c for c in changes if c > t + 0.3), duration)
        out.append((t, key, float(min(lift - t + 0.35, 7.0, duration - t)), touch, x, why))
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


def steady(x, amount=0.6):
    """Hold the piano near one level, so a fading chord does not leave a hole. Real silence stays silent."""
    hop = RATE // 20
    power = np.mean(x[: len(x) // hop * hop].reshape(-1, hop, 2) ** 2, axis=(1, 2))
    window = np.hanning(31)
    level = np.sqrt(np.convolve(np.pad(power, 15, mode="edge"), window / window.sum(), "valid"))
    usual = np.percentile(level[level > level.max() * 0.03], 60)
    gain = np.clip((usual / np.maximum(level, usual * 0.05)) ** amount, 0.5, 2.5)
    return x * np.interp(np.arange(len(x)) / hop, np.arange(len(gain)) + 0.5, gain)[:, None]


def accompany(events, duration, name="", *, lines=(), last=True, busy=(), rests=(), voice=None, voice_rate=RATE, level=-15.0, dip=0.3):
    """The finished stereo part, or None. level is dB relative to the speaking voice, dip how much softer it plays under it."""
    notes = plan(events, duration, name, last, lines, busy, rests)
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
    out *= speech * np.interp(np.arange(len(out)) / RATE, np.arange(len(gain)) / 100, gain)[:, None]
    return out.astype(np.float32)
