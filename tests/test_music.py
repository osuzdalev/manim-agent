"""The jazz piano: where it plays, how loud, how low, and that it stays out of the way."""

import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
sys.path.insert(0, str(SKILL / "assets/films"))
sys.path.insert(0, str(SKILL / "scripts"))
import beats
import film_tools
import jazz_piano as piano
import voice

LINES = [[0.6, 4.2, "Here is one change."], [5.0, 9.0, "How long does it take?"], [13.0, 24.0, "Four weeks, and a long sentence about why."], [25.0, 29.0, "So it is done."]]
LENGTH = 34


def speech(rate=24_000):
    """Noise where the lines are, shaped a little like syllables."""
    rng, t = np.random.default_rng(1), np.arange(LENGTH * rate) / rate
    on = sum(((t >= a) & (t < b)).astype(float) for a, b, _ in LINES)
    return 0.14 * rng.standard_normal(len(t)) * on * (1 + 0.4 * np.sin(2 * np.pi * 4 * t))


def db(x):
    return 10 * np.log10(np.mean(np.square(x)) + 1e-20)


def event(play, start, end, kind, x=0.0, size=0.1, text=False, **more):
    return {"play": play, "start": start, "end": end, "kind": kind, "x": x, "size": size, "text": text, **more}


EVENTS = [
    event(1, 0.6, 1.4, "appear"),
    *[event(2, 3.0 + 0.4 * i, 3.5 + 0.4 * i, "appear", x=i - 2) for i in range(5)],
    event(3, 9.6, 11.6, "shrink", x=3),
    event(4, 12.0, 12.6, "accent", x=-4),
    event(5, 16.0, 16.8, "leave"), event(5, 16.0, 16.8, "appear"),
    event(6, 20.0, 20.5, "appear", size=0.004, text=True),
    event(7, 33.2, 33.9, "leave", size=0.8),
]  # fmt: skip


class JazzPianoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = speech()
        cls.part = piano.accompany(EVENTS, LENGTH, "Scene", curtain=33.2, lines=LINES, voice=cls.voice, voice_rate=24_000)
        cls.notes = piano.plan(EVENTS, LENGTH, "Scene", curtain=33.2, lines=LINES)

    def test_only_the_moments_that_matter(self):
        kinds = [g["kind"] for g in piano.moments(EVENTS, LENGTH, 33.2)]
        self.assertEqual(kinds, ["appear", "shrink", "appear"])  # no accent, no label, no exit
        for t, *_ in self.notes:
            self.assertTrue(any(e["start"] - 0.05 <= t <= e["end"] + 0.4 for e in EVENTS), t)
        self.assertEqual(piano.plan([], LENGTH, "Scene", lines=LINES), [])
        named = [dict(e, chord=e["play"] == 6) for e in EVENTS]  # the scene may choose a small thing, and then it is the only one
        self.assertTrue(all(20 <= n[0] < 21 for n in piano.plan(named, LENGTH, "Scene", curtain=33.2)))
        crowd = [event(i, i * 0.8, i * 0.8 + 0.5, "appear") for i in range(40)]
        self.assertLessEqual(len(piano.moments(crowd, LENGTH)), round(LENGTH / 9))

    def test_a_movement_is_a_progression_that_lands_with_it(self):
        move = [n for n in self.notes if 9.6 <= n[0] <= 11.9]
        self.assertGreaterEqual(len({n[5] for n in move}), 2)
        self.assertTrue(all(11.3 < n[0] < 11.8 for n in move if n[5] == move[-1][5]))
        build = [n for n in piano.plan([dict(e, chord=e["play"] == 2) for e in EVENTS], LENGTH, "S") if n[0] < 6]
        self.assertGreater(build[-1][0] - build[0][0], 1.2)  # things that gather gather one chord, from the bass up
        self.assertEqual([n[1] for n in build], sorted(n[1] for n in build))
        self.assertEqual({n[5] for n in self.notes if n[0] > 15}, {"D.69"})  # the film ends at home

    def test_low_full_and_varied(self):
        chords = {c for group in piano.PHRASES.values() for p in group for c in p.split()}
        self.assertGreater(len(chords), 25)
        for chord in chords:
            hand = piano.voicing(chord)
            self.assertEqual(len(hand), 6)
            self.assertLess(hand[0], 45)
            self.assertLessEqual(max(hand), piano.CEILING)
        events = [event(i, i * 6, i * 6 + 1.6, "move") for i in range(10)]
        a, b = ({n[5] for n in piano.plan(events, 70, "S", order=k)} for k in (0, 1))
        self.assertGreater(len(a), 9)
        self.assertGreater(len(a ^ b), 4)

    def test_the_sound_leaves_with_the_picture(self):
        near = [*EVENTS[:-1], event(8, 32.4, 32.9, "appear", size=0.9), EVENTS[-1]]
        self.assertFalse([n for n in piano.plan(near, LENGTH, "Scene", curtain=33.2) if n[0] > 31])  # nothing is struck to be cut off
        ringing = [event(1, 30, 30.5, "appear")]
        part = piano.accompany(ringing, LENGTH, "Scene", curtain=33.2, voice=self.voice, voice_rate=24_000)
        steps = [db(part[round(t * 48_000) : round((t + 0.2) * 48_000)]) for t in (32.4, 32.9, 33.2, 33.5)]
        self.assertEqual(steps, sorted(steps, reverse=True))
        self.assertLess(np.abs(part[-round(0.12 * 48_000) :]).max(), 1e-4)

    def test_same_film_same_music(self):
        again = piano.accompany(EVENTS, LENGTH, "Scene", curtain=33.2, lines=LINES, voice=self.voice, voice_rate=24_000)
        np.testing.assert_array_equal(self.part, again)

    def test_a_little_softer_under_the_voice_and_never_clipping(self):
        said = db(self.voice[self.voice != 0])
        level = lambda dip: piano.accompany(EVENTS, LENGTH, "Scene", voice=self.voice, voice_rate=24_000, dip=dip)[round(1.8 * 48_000) : 4 * 48_000]  # noqa: E731
        self.assertAlmostEqual(db(level(0.3)) - db(level(0)), 20 * np.log10(0.7), delta=0.3)
        self.assertLess(db(self.part) - said, -12)
        self.assertLess(np.abs(self.part).max(), 0.5)

    def test_consonants_keep_their_band(self):
        power = np.abs(np.fft.rfft(self.part.mean(axis=1))) ** 2
        f = np.fft.rfftfreq(len(self.part), 1 / 48_000)
        self.assertLess(10 * np.log10(power[f > 2_500].sum() / power.sum()), -45)

    def test_the_right_hand_moves_by_small_steps(self):
        for phrase in (p for group in piano.PHRASES.values() for p in group):
            hand = None
            for chord in phrase.split():
                before, hand = hand, piano.voicing(chord, hand)
                if before:
                    self.assertLess(np.mean([min(abs(k - b) for b in before[2:]) for k in hand[2:]]), 3.1)

    def test_scene_chords_and_rests_win(self):
        notes = piano.plan(EVENTS, LENGTH, "Scene", busy=[0.8], rests=[(14, 21)])
        self.assertFalse([n for n in notes if n[0] < 2.3 or 13 < n[0] < 21])
        part = piano.accompany(EVENTS, LENGTH, "Scene", rests=[(24, 30)], voice=self.voice, voice_rate=24_000)
        self.assertFalse(part[24 * 48_000 : 30 * 48_000].any())

    def test_score_uses_it_only_when_asked_and_never_in_a_demonstration(self):
        score, folder = film_tools.Score(LENGTH), Path("missing")
        self.assertIsNotNone(score.accompaniment(EVENTS, LINES, "Scene", folder))
        self.assertIsNone(score.accompaniment([], LINES, "Scene", folder))
        for off in ({"accompaniment": "none"}, {"music": "none"}):
            with patch.dict(film_tools.SOUND, off):
                self.assertIsNone(score.accompaniment(EVENTS, LINES, "Scene", folder))
        self.assertIsNone(beats.music().accompaniment(EVENTS, LINES, "HearingBeats", folder))
        score.harmony(2.0, (50, 57, 64))
        self.assertEqual((score.events, score.demonstration), ([2.0], False))


class WatchingTests(unittest.TestCase):
    def test_a_chapter_notes_what_it_shows(self):
        import manim as m

        class Watched(film_tools.Chapter):
            def setup(self):
                self.keys, self.length, self.score, self.shown, self.plays, self.curtain = {}, 12, film_tools.Score(12), [], 0, None

            def construct(self):
                dots = m.VGroup(*[m.Dot([i, 0, 0]) for i in range(3)])
                box, word = m.Square(1.0), film_tools.words("label", 20)
                self.go(0.5, 2, m.LaggedStart(*[m.FadeIn(d) for d in dots], lag_ratio=0.5))
                self.go(3, 1, m.FadeIn(box), m.FadeIn(word))
                self.go(4.5, 1, box.animate.scale(2))
                self.go(6, 1, box.animate.shift(2 * m.UP))
                self.go(7.5, 0.5, m.Indicate(word))
                self.go(9, 1, m.FadeOut(dots, box), chord=True)
                self.leave()

        with m.tempconfig({"dry_run": True, "verbosity": "ERROR", "progress_bar": "none", "frame_rate": 15}):
            scene = Watched()
            scene.render()
        self.assertEqual([e["kind"] for e in scene.shown], ["appear"] * 5 + ["grow", "move", "accent", "leave", "leave"])
        self.assertEqual([e["chord"] for e in scene.shown[-2:]], [True, False])
        self.assertAlmostEqual(scene.curtain, 11.2, delta=0.1)
        for e, start in zip(scene.shown, (0.5, 1.0, 1.5), strict=False):
            self.assertAlmostEqual(e["start"], start, delta=0.07)
        self.assertEqual([round(e["x"]) for e in scene.shown[:3]], [0, 1, 2])
        self.assertTrue(scene.shown[4]["text"])
        self.assertGreater(scene.shown[6]["far"], 1)


class PaceTests(unittest.TestCase):
    def test_named_pauses_and_measured_defaults(self):
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "script.toml"
            line = '[[chapter.line]]\nkey = "{}"\ntext = "Hi there."\n{}'
            path.write_text('[[chapter]]\nscene = "A"\n' + line.format("a", "") + line.format("b", "") + line.format("c", 'pause = "think"\n'))
            self.assertEqual([x[1] for x in voice.read_script(path)[0][2]], [0.6, voice.PAUSES["breath"], voice.PAUSES["think"]])
            path.write_text('[[chapter]]\nscene = "A"\n' + line.format("a", 'pause = "ages"\n'))
            with self.assertRaisesRegex(ValueError, "think"):
                voice.read_script(path)

    def test_pace_notes(self):
        chapters = [("A", 1, [("a", 0.6, "Can you see why?", ""), ("b", 0.8, "word " * 50, "")])]
        with contextlib.redirect_stdout(io.StringIO()):
            notes = "\n".join(voice.pace(200, 55, 3, 58, chapters))
        for text in ("dense", "breathless", "b: a sentence of 50", "a: this gives the viewer a task"):
            self.assertIn(text, notes)


if __name__ == "__main__":
    unittest.main()
