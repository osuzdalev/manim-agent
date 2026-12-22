"""Small CE helpers for explanatory films. No external fonts or media required.

Fonts, colours, background and music follow the settings that `manim-agent render` passes in.
The file also works alone, with the defaults below.
"""

import json
import os
import tempfile
import tomllib
import wave
from itertools import pairwise
from pathlib import Path

import manim as m
import numpy as np

SETTINGS = json.loads(os.environ.get("MANIM_AGENT_SETTINGS") or "{}")
STYLE = {"title_font": "serif", "text_font": "sans-serif", "mono_font": "monospace", "background": "#000000"}
STYLE |= SETTINGS.get("style", {})
SOUND = {"music": "piano", "under_voice": 0.39, "accompaniment": "jazz piano", "accompaniment_level": -15, "accompaniment_dip": 0.3}
SOUND |= SETTINGS.get("sound", {})
SERIF, SANS, MONO = STYLE["title_font"], STYLE["text_font"], STYLE["mono_font"]
m.config.background_color = STYLE["background"]

# The same values as [palette] in config.toml, measured in 3Blue1Brown's videos. Use these names, not CE's:
# CE's YELLOW is a pale gold, and its _A and _B shades look faded on black.
PALETTE = {
    "focus": "#FFEF00", "main": "#4FBBDE", "good": "#7FB565", "bad": "#FF6F53",
    "teal": "#52C3B3", "pink": "#DB5BBE", "orange": "#FF8D2A", "deep": "#156D8A",
    "text": "#FFFFFF", "label": "#BBBBBB", "guide": "#888888", "area": 0.65, "tint": 0.4, "dim": 0.3,
}  # fmt: skip
PALETTE |= SETTINGS.get("palette", {})
FOCUS, MAIN, GOOD, BAD, TEAL, PINK, ORANGE, DEEP, TEXT, LABEL, GUIDE = (
    m.ManimColor(PALETTE[k])
    for k in ("focus", "main", "good", "bad", "teal", "pink", "orange", "deep", "text", "label", "guide")
)
AREA, TINT, DIM = PALETTE["area"], PALETTE["tint"], PALETTE["dim"]


def title(words, y=3.23, size=47):
    """Use a book face for the question, leaving the diagram most of the frame."""
    return fit(m.Text(words, font=SERIF, font_size=size), 12.9).set_y(y)


def label(words, size=27, color=TEXT):
    return m.Text(words, font=SANS, font_size=size, color=color)


def words(text, size=28, color=TEXT, font=SANS, **kw):
    """Lay text out large, then scale. Pango spaces small glyphs unevenly."""
    t = m.Text(text, font=font, font_size=size * 4, color=color, **kw).scale(0.25)
    glyphs = "".join(text.split())
    t.sits_on = next((i for i, c in enumerate(glyphs) if c not in "gjpqy,;_()Q→"), 0)
    t.point_size = size
    return t


def seat(t, y):
    """Centre a label by its baseline, so descenders do not lift a word above its neighbours."""
    return t.shift(m.UP * (y - 0.0036 * t.point_size - t[t.sits_on].get_bottom()[1]))


def mono(text, size=26, color=TEXT):
    return words(text, size, color, MONO)


def heading(text, size=42):
    return words(text, size, font=SERIF).set_y(3.3)


def person(height=0.6, color=GOOD):
    head = m.Circle(radius=0.2, color=color, fill_color=color, fill_opacity=1, stroke_width=0)
    body = m.ArcPolygon(
        [-0.38, 0, 0], [0.38, 0, 0], color=color, fill_color=color, fill_opacity=1, stroke_width=0,
        arc_config=[{"angle": 0}, {"angle": m.PI}],
    )
    # Keep only the outline. The arcs inside ArcPolygon turn white under set_opacity.
    body = m.VMobject(color=color, fill_color=color, fill_opacity=1, stroke_width=0).set_points(body.points)
    body.next_to(head, m.DOWN, buff=0.06)
    return m.VGroup(head, body).scale_to_fit_height(height)


def tick(size=0.3, color=GOOD):
    return m.VMobject(color=color, stroke_width=5).set_points_as_corners(
        [[-0.5, 0, 0], [-0.12, -0.38, 0], [0.55, 0.45, 0]]).scale(size)


def cross(size=0.3, color=BAD):
    return m.VGroup(
        m.Line([-0.4, -0.4, 0], [0.4, 0.4, 0], color=color, stroke_width=5),
        m.Line([-0.4, 0.4, 0], [0.4, -0.4, 0], color=color, stroke_width=5),
    ).scale(size)


def page(width, height, color=LABEL):
    """A sheet with a folded corner."""
    c = min(0.34, height * 0.28)
    w, h = width / 2, height / 2
    sheet = m.Polygon([-w, -h, 0], [w, -h, 0], [w, h - c, 0], [w - c, h, 0], [-w, h, 0],
                      color=color, fill_color=m.GREY_E, fill_opacity=0.55, stroke_width=2.4)
    fold = m.VMobject(color=color, stroke_width=2.4).set_points_as_corners(
        [[w - c, h, 0], [w - c, h - c, 0], [w, h - c, 0]])
    return m.VGroup(sheet, fold)


def fit(obj, width):
    if obj.width > width:
        obj.scale_to_fit_width(width)
    return obj


def light(point, color=FOCUS, radius=0.075):
    """A solid core in the full colour with a soft falloff. A white centre would read as white, not as the colour."""
    return m.VGroup(
        *[
            m.Dot(point, radius=radius * k, color=color, fill_opacity=opacity)
            for k, opacity in [(5.5, 0.035), (3.9, 0.055), (2.6, 0.115), (1.7, 0.22), (1, 1)]
        ]
    )


def segments(obj, starts, ends):
    """Batch independent 3D segments as disjoint cubic subpaths in a Cairo VMobject."""
    starts, ends = np.asarray(starts, float), np.asarray(ends, float)
    if starts.shape != ends.shape or starts.ndim != 2 or starts.shape[1] != 3:
        raise ValueError("Expected two arrays of shape (n, 3)")
    delta = (ends - starts) / 3
    return obj.set_points(np.stack([starts, starts + delta, ends - delta, ends], axis=1).reshape(-1, 3))


def ramp(value, lo=0.0, hi=1.0):
    """Quintic ease with an explicit interval, scalar or vector."""
    u = np.clip((value - lo) / (hi - lo), 0.0, 1.0)
    return u**3 * (10.0 + u * (-15.0 + u * 6.0))


def captions(scene, lines):
    """Author optional SRT descriptions on the same clock as the animation."""
    end = 0
    for start, stop, words in lines:
        if start < end or stop <= start:
            raise ValueError("Caption times must be increasing and disjoint")
        scene.add_subcaption(words, duration=stop - start, offset=start)
        end = stop


class Score:
    """An original stereo cue sheet, synthesized in memory at 48 kHz.

    Call play() before the first animation. CE can skip add_sound immediately
    after a cached play. FILM_AUDIO=0 mutes the film. FILM_AUDIO=score omits voice.
    In a Chapter, a jazz piano plays the moments that matter unless the settings say otherwise.
    """

    rate = 48_000

    def __init__(self, duration):
        self.samples = np.zeros((round(self.rate * duration), 2), np.float32)
        self.events, self.rests, self.demonstration, self.waiting = [], [], False, None

    def rest(self, start, end):
        """Keep the accompaniment out of this stretch. The scene's own cues still sound."""
        self.rests.append((start, end))

    def mix(self, start, mono, pan=0.0):
        """Add your own sound. It is taken for a demonstration, so the scene gets no accompaniment."""
        self.demonstration = True
        self._mix(start, mono, pan)

    def _mix(self, start, mono, pan=0.0):
        i = round(start * self.rate)
        if i < 0 or i >= len(self.samples) or abs(pan) > 1:
            raise ValueError("Check cue position and pan")
        n = min(len(mono), len(self.samples) - i)
        gains = np.sqrt([1 - pan, 1 + pan])
        self.samples[i : i + n] += mono[:n, None] * gains

    def harmony(self, start, notes, *, duration=2.8, level=0.084, pan=0.0, spread=0.12):
        """One soft electric-piano sonority for one event. No backing rhythm.

        notes contains simultaneous MIDI pitches. Energy normalization keeps a
        denser chord from crowding the voice. Partial amplitudes decay faster
        than the fundamental. No external instruments, samples or clicks.
        """
        if len(notes) == 0 or duration <= 0 or not 0 < level <= 1:
            raise ValueError("Check pitches, level and duration")
        if SOUND["music"] == "none":
            return
        self.events.append(start)
        t = np.arange(round(self.rate * duration)) / self.rate
        env = ramp(t, 0, 0.029) * ramp(duration - t, 0, min(0.52, duration / 2))
        env *= np.exp(-2.7 * t / duration)
        for i, midi in enumerate(notes):
            f = 440 * 2 ** ((midi - 69) / 12)
            phase = np.pi * 2 * f * t
            # Warm fundamental with a soft tine that recedes into the note.
            tone = np.sin(phase + 0.38 * np.exp(-3.9 * t) * np.sin(phase * 2))
            tone += 0.13 * np.exp(-1.9 * t) * np.sin(phase * 2.001)
            tone += 0.053 * np.exp(-5.1 * t) * np.sin(phase * 5.012)
            mono = level * env * tone / np.sqrt(len(notes))
            offset = 0 if len(notes) == 1 else 2 * i / (len(notes) - 1) - 1
            place = np.clip(pan + spread * offset, -1, 1)
            self._mix(start, mono, place)
            # Quiet early room reflections. They never serve as a beat.
            for delay, gain in ((0.039, 0.092), (0.057, 0.062), (0.088, 0.038)):
                if start + delay < len(self.samples) / self.rate:
                    self._mix(start + delay, gain * mono, -place)

    def growing_chord(self, times, pitches, *, level=0.12, release=3.0, spread=0.4):
        """Add one pitch per visual event. Gently retire the previous voicing.

        Keeping each cue in its own buffer avoids cancellation when a shared
        pitch returns partway through a previous note's decay. Other sounds
        on the master track stay untouched.
        """
        if len(times) == 0 or len(times) != len(pitches):
            raise ValueError("Provide one pitch for each onset")
        if any(not np.isfinite(t) for t in times) or any(b <= a for a, b in pairwise(times)):
            raise ValueError("Cue times must increase")
        for i, t in enumerate(times):
            duration = release if i == len(times) - 1 else 2.4
            chunk = Score(duration)
            chunk.harmony(0, pitches[: i + 1], level=level, duration=duration, spread=spread)
            if i + 1 < len(times):
                gap = times[i + 1] - t
                x = np.arange(len(chunk.samples)) / self.rate
                chunk.samples *= ramp(gap - x, 0, min(0.23, gap / 3))[:, None]
            start = round(t * self.rate)
            if start < 0 or start >= len(self.samples):
                raise ValueError("A chord starts outside the film")
            if SOUND["music"] != "none":
                self.events.append(t)
            n = min(len(chunk.samples), len(self.samples) - start)
            self.samples[start : start + n] += chunk.samples[:n]

    def play(self, scene, *, under_voice=None):
        under_voice = SOUND["under_voice"] if under_voice is None else under_voice
        folder = Path(__file__).resolve().parent
        name = type(scene).__name__
        script, lines = folder / f"{name}.json", []
        if script.is_file():
            cues = json.loads(script.read_text(encoding="utf-8"))
            if round(cues["duration"] * self.rate) != len(self.samples):
                raise ValueError(f"{name} has a different script and score length")
            lines = cues["lines"]
            captions(scene, lines)

        if os.environ.get("FILM_AUDIO") == "0" or m.config.dry_run:
            return
        recording = folder / "voice" / f"{name}.wav"
        if not recording.is_file():  # your own take comes before the generated one
            recording = folder / ".work/voice" / f"{name}.wav"
        voiced = recording.is_file() and os.environ.get("FILM_AUDIO") != "score"
        self.waiting = {"recording": recording if voiced else None, "under_voice": under_voice, "lines": lines, "folder": folder}
        if not isinstance(scene, Chapter):
            self.finish(scene)

    def finish(self, scene, events=(), curtain=None):
        """Mix everything and lay it under the picture. A Chapter calls this at its end, when it knows what was shown."""
        if self.waiting is None:
            return
        w, self.waiting = self.waiting, None
        piano = self.accompaniment(events, w["lines"], type(scene).__name__, w["folder"], w["recording"], curtain)
        if w["recording"] is None and piano is None and not np.any(self.samples):
            return
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "score.wav"
            self.write_wav(path, w["recording"], under_voice=w["under_voice"], piano=piano)
            scene.add_sound(str(path), time_offset=-scene.time)

    def accompaniment(self, events, lines, name, folder, recording=None, curtain=None):
        """The jazz piano for these visual events, levelled against the voice. None when it should not play."""
        if "none" in (SOUND["music"], SOUND["accompaniment"]) or self.demonstration or not events:
            return None
        import jazz_piano

        film = folder / "film.toml"
        scenes = tomllib.loads(film.read_text(encoding="utf-8")).get("scenes", []) if film.is_file() else []
        voice, rate = None, self.rate
        if recording is not None:
            with wave.open(str(recording), "rb") as src:
                rate, wide = src.getframerate(), (src.getnchannels(), src.getsampwidth())
                if wide[1] != 2:
                    return None  # write_wav explains what is wrong with this recording
                voice = np.frombuffer(src.readframes(src.getnframes()), "<i2").reshape(-1, wide[0]).mean(axis=1) / 32768
        return jazz_piano.accompany(
            events, len(self.samples) / self.rate, name, lines=lines, last=name not in scenes[:-1], busy=self.events, rests=self.rests, curtain=curtain, order=scenes.index(name) if name in scenes else 0,
            voice=voice, voice_rate=rate, level=SOUND["accompaniment_level"], dip=SOUND["accompaniment_dip"],
        )  # fmt: skip

    def write_wav(self, path, recording=None, *, under_voice=0.30, piano=None):
        """Render the same audio independently when only a voice take has changed."""
        audio = self.samples.copy()
        if recording is not None:
            with wave.open(str(recording), "rb") as src:
                channels = src.getnchannels()
                if channels not in (1, 2) or src.getsampwidth() != 2:
                    raise ValueError(
                        "Supply a mono or stereo 16-bit PCM WAV. Use --timed for a monster voice."
                    )
                duration = src.getnframes() / src.getframerate()
                if duration > len(audio) / self.rate + 0.001:
                    raise ValueError("The narration would be cut off. Retime the film.")
                factor = self.rate / src.getframerate()
                pcm = src.readframes(src.getnframes())
                voice = np.frombuffer(pcm, dtype="<i2").reshape(-1, channels) / 32768
            if len(voice) == 0 or not np.any(voice):
                raise ValueError("Empty narration file")
            # Leave headroom for both sources. A full mix can be rendered with
            # nothing installed beyond CE and the supplied PCM recording.
            audio *= under_voice
            t = np.arange(min(round(len(voice) * factor), len(audio))) / factor
            grid = np.arange(len(voice))
            if channels == 1:
                audio[: len(t)] += np.interp(t, grid, voice[:, 0])[:, None]
            else:
                for column in range(2):
                    audio[: len(t), column] += np.interp(t, grid, voice[:, column])
        if piano is not None:
            audio += piano
        fade = min(round(0.35 * self.rate), len(audio))
        audio[-fade:] *= np.linspace(1, 0, fade)[:, None]
        peak = np.max(np.abs(audio))
        if not np.isfinite(peak) or peak == 0:
            raise ValueError("Empty or invalid score")
        audio *= min(1.0, 0.8 / peak)
        with Path(path).open("xb") as raw, wave.open(raw, "wb") as file:
            file.setparams((2, 2, self.rate, 0, "NONE", "not compressed"))
            file.writeframes(np.rint(audio * 32767).astype("<i2").tobytes())


def until(scene, end, *animations, **options):
    """Land on an absolute cue, rounded to the closest output frame.

    End times can come from the narration or an event model. Do not silently
    skip a late cue. Avoid accumulating a floating-point extra frame on Cairo.
    """
    fps = float(m.config.frame_rate)
    frames = round((end - scene.time) * fps)
    if frames < 1:
        raise ValueError(f"No time for the cue ending at {end:.3f}s (now {scene.time:.3f}s)")
    if animations:
        scene.play(*animations, run_time=(frames - 1e-7) / fps, **options)
    else:
        scene.pause((frames + 1e-7) / fps)


def leaves(animation, start, seconds):
    """Every single animation inside groups and lagged starts, with the moment it really begins and ends."""
    if isinstance(animation, m.AnimationGroup) and len(animation.animations):
        scale = seconds / max(animation.max_end_time, 1e-6)
        for part, a, b in animation.anims_with_timings:
            yield from leaves(part, start + a * scale, (b - a) * scale)
    else:
        yield animation, start, start + seconds


def seen(animation):
    """What a viewer would say this animation does, or None when nothing visible changes."""
    thing, target = animation.mobject, getattr(animation, "target_mobject", None)
    if isinstance(thing, m.ValueTracker):
        return {"kind": "run", "x": 0.0, "size": 0.05, "text": False}
    if thing is None or not thing.family_members_with_points():
        return None
    target = getattr(thing, "target", None) if target is None else target
    shape = target if animation.is_introducer() and target is not None and target.family_members_with_points() else thing
    size, x = shape.width * shape.height / (m.config.frame_width * m.config.frame_height), float(shape.get_x())
    letters = all(isinstance(q, (m.Text, m.MarkupText)) or not q.submobjects for q in shape.submobjects) and isinstance(shape, (m.VGroup, m.Text))
    text = isinstance(shape, (m.Text, m.MarkupText, m.MathTex)) or letters and any(isinstance(q, m.Text) for q in shape.submobjects)
    out = {"x": float(np.clip(x, -7, 7)), "size": float(max(size, shape.width / 200, shape.height / 200)), "text": bool(text)}
    if isinstance(animation, (m.Indicate, m.Circumscribe, m.Flash, m.FocusOn, m.Wiggle, m.ApplyWave, m.ShowPassingFlash)):
        return out | {"kind": "accent"}
    if isinstance(animation, m.MoveAlongPath):
        return out | {"kind": "move"}
    if animation.is_remover() and not isinstance(animation, m.ReplacementTransform):
        return out | {"kind": "leave"}
    if animation.is_introducer() and not isinstance(animation, m.ReplacementTransform):
        return out | {"kind": "appear", "drawn": isinstance(animation, m.Create) and not text}
    if target is not None and target.family_members_with_points():
        step = target.get_center() - thing.get_center()
        ratio = (target.width + target.height) / max(thing.width + thing.height, 1e-6)
        if ratio > 1.15 or ratio < 0.87:
            return out | {"kind": "grow" if ratio > 1 else "shrink"}
        if np.linalg.norm(step) > 0.25:
            return out | {"kind": "move", "far": float(np.linalg.norm(step))}
        return out | {"kind": "change"}
    return out | {"kind": "change"}


class Chapter(m.Scene):
    """A scene timed by its script. at() finds a spoken moment, go() waits for it and plays.

    Write every start as at(key, part), with part from 0 to 1 through that line.
    A LATE message in the render log means the picture could not keep up.
    Say chord=True on the few moments that carry the story, and the piano plays those alone.
    If a scene names none, the largest are chosen. For what an updater does, call self.mark.
    """

    def setup(self):
        data = json.loads((Path(__file__).parent / f"{type(self).__name__}.json").read_text(encoding="utf-8"))
        self.keys, self.length = data["keys"], data["duration"]
        self.score, self.shown, self.plays, self.curtain = Score(self.length), [], 0, None

    def at(self, key, part=0.0):
        a, b = self.keys[key]
        return a + (b - a) * part

    def go(self, start, seconds, *animations, chord=False):
        if start - self.time > 0.04:
            until(self, start)
        elif self.time - start > 0.25:
            print(f"LATE {type(self).__name__} wanted {start:.2f}, now {self.time:.2f}")
        until(self, self.time + seconds, *animations, **({"chord": True} if chord else {}))

    def mark(self, *times, kind="appear", x=0.0, size=0.05):
        """Give the piano a moment that an updater makes. Several times gather one chord, note by note."""
        self.plays += 1
        self.shown += [{"play": self.plays, "start": t, "end": t + 0.1, "kind": kind, "x": x, "size": size, "text": False, "chord": True} for t in times]

    def play(self, *animations, chord=False, **kwargs):
        """Play, and remember what was seen and when. chord=True makes it one of the moments that get music."""
        ready, start = self.compile_animations(*animations, **kwargs), self.time
        self.plays += 1
        for whole in ready:
            for one, a, b in leaves(whole, start, whole.run_time):
                note = seen(one)
                if note:
                    self.shown.append(note | {"play": self.plays, "start": a, "end": b, "chord": chord})
        super().play(*ready)

    def tear_down(self):
        self.score.finish(self, self.shown, self.curtain)
        super().tear_down()

    def leave(self, seconds=0.7):
        everything = m.Group(*self.mobjects)
        self.curtain = max(self.time, self.length - seconds - 0.1)  # no new sound from here, and the last one fades too
        self.go(self.length - seconds - 0.1, seconds, m.FadeOut(everything))
        if self.length - self.time > 0.5 / m.config.frame_rate:  # a late scene may already have used its last frame
            until(self, self.length)
