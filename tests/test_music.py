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


class JazzPianoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = speech()
        cls.part = piano.accompany(LINES, LENGTH, "Scene", voice=cls.voice, voice_rate=24_000)

    def test_same_scene_same_music_another_scene_another(self):
        again = piano.accompany(LINES, LENGTH, "Scene", voice=self.voice, voice_rate=24_000)
        np.testing.assert_array_equal(self.part, again)
        self.assertNotEqual(piano.plan(LINES, LENGTH, "Scene"), piano.plan(LINES, LENGTH, "Other"))

    def test_it_stays_present_under_the_voice(self):
        second = lambda x, rate, t: db(x[round(t * rate) : round((t + 1) * rate)])  # noqa: E731
        said = db(self.voice[self.voice != 0])
        under = [second(self.part, 48_000, t) - said for a, b, _ in LINES for t in np.arange(a + 0.3, b - 1, 0.5)]
        pause = db(self.part[round(9.6 * 48_000) : round(12.4 * 48_000)]) - said
        self.assertAlmostEqual(np.mean(under), pause - 3.1, delta=2.5)  # 30% softer
        self.assertGreater(min(under), pause - 9)  # and never gone
        with_dip = piano.accompany(LINES, LENGTH, "Scene", voice=self.voice, voice_rate=24_000, dip=0.6)
        self.assertLess(db(with_dip), db(self.part) - 1)

    def test_it_never_covers_the_voice_or_clips(self):
        inside = np.zeros(len(self.part), bool)
        for a, b, _ in LINES:
            inside[round((a + 0.3) * 48_000) : round(b * 48_000)] = True
        pause = self.part[round(9.6 * 48_000) : round(12.4 * 48_000)]
        said = db(self.voice[self.voice != 0])
        self.assertLess(db(self.part[inside]) - said, -14)
        self.assertLess(db(pause) - said, -10)
        self.assertLess(np.abs(self.part).max(), 0.5)

    def test_consonants_keep_their_band(self):
        power = np.abs(np.fft.rfft(self.part.mean(axis=1))) ** 2
        f = np.fft.rfftfreq(len(self.part), 1 / 48_000)
        self.assertLess(10 * np.log10(power[f > 2_500].sum() / power.sum()), -45)

    def test_phrases_live_in_pauses_and_follow_the_script(self):
        notes = piano.plan(LINES, LENGTH, "Scene")
        for t, *_, part in notes:
            if part == "phrase":
                self.assertFalse(any(a - 0.3 < t < b for a, b, _ in LINES), t)
        self.assertTrue(any(9.0 < t < 13.0 for t, *_ in notes))
        tail = {round(k) % 12 for t, k, *_, part in notes if t > 29 and part == "chord"}
        self.assertEqual(tail, {2, 6, 11, 4, 9})  # D6/9: the last line resolves
        open_end = {round(k) % 12 for t, k, *_, part in piano.plan(LINES, LENGTH, "Scene", last=False) if t > 29 and part == "chord"}
        self.assertNotEqual(tail, open_end)
        self.assertLess(len(notes), LENGTH * 2)

    def test_no_beat(self):
        starts = sorted({round(t, 1) for t, *_ in piano.plan(LINES * 1, LENGTH, "Scene")})
        gaps = np.diff([s for i, s in enumerate(starts) if not i or s - starts[i - 1] > 0.25])
        self.assertGreater(np.std(gaps) / np.mean(gaps), 0.4)

    def test_voices_move_by_small_steps(self):
        for walk in piano.WALKS:
            hand = None
            for chord in (*walk, "sus", "I", "V", "I6"):
                before, hand = hand, piano.voicing(chord, hand)
                self.assertTrue(all(53 <= k <= 75 for k in hand))
                if before:
                    self.assertLess(np.mean([min(abs(k - b) for b in before) for k in hand]), 3.1)

    def test_scene_chords_and_rests_win(self):
        notes = piano.plan(LINES, LENGTH, "Scene", busy=[9.5], rests=[(24, 30)])
        self.assertFalse([t for t, *_ in notes if 8.95 < t < 10.9 or 22.85 < t < 30.2])
        part = piano.accompany(LINES, LENGTH, "Scene", rests=[(24, 30)], voice=self.voice, voice_rate=24_000)
        self.assertFalse(part[24 * 48_000 : 30 * 48_000].any())

    def test_score_uses_it_only_when_asked_and_never_in_a_demonstration(self):
        score, folder = film_tools.Score(LENGTH), Path("missing")
        self.assertIsNotNone(score.accompaniment(LINES, "Scene", folder))
        self.assertIsNone(score.accompaniment([], "Scene", folder))
        for off in ({"accompaniment": "none"}, {"music": "none"}):
            with patch.dict(film_tools.SOUND, off):
                self.assertIsNone(score.accompaniment(LINES, "Scene", folder))
        self.assertIsNone(beats.music().accompaniment(LINES, "HearingBeats", folder))
        score.harmony(2.0, (50, 57, 64))
        self.assertEqual((score.events, score.demonstration), ([2.0], False))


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
