"""The jazz piano: where it plays, how loud, how low, and that it stays out of the way."""

import sys
import unittest
from pathlib import Path

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
sys.path.insert(0, str(SKILL / "assets/films"))
sys.path.insert(0, str(SKILL / "scripts"))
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

    def test_density_is_a_cursor_from_named_to_everything(self):
        crowd = [event(i, i * 2.0, i * 2.0 + 0.5, "appear", size=0.02 + i / 1000) for i in range(16)]
        count = lambda d, events=crowd: len(piano.moments(events, LENGTH, density=d))  # noqa: E731
        self.assertEqual((count(0), count(0.5)), (0, 8))
        self.assertGreater(count(1), 13)
        named = [dict(e, chord="steady") if e["play"] == 3 else e for e in crowd]
        self.assertEqual([g["play"] for g in piano.moments(named, LENGTH, density=0)], [3])
        for t, *_ in self.notes:
            self.assertTrue(any(e["start"] - 0.05 <= t <= e["end"] + 0.4 for e in EVENTS), t)
        self.assertEqual(piano.plan([], LENGTH, "Scene", lines=LINES), [])

    def test_every_direction_is_really_heard(self):
        for feel, ways in piano.PHRASES.items():
            for way, phrases in ways.items():
                for phrase in phrases:
                    hands = piano.path(phrase.split(), way, piano.HEIGHT[feel])
                    for note in (0, -1):  # the bass and the top note
                        steps, top = np.diff([h[note] for h in hands]), len(hands) // 2
                        climb = {"up": steps, "down": -steps, "circle": np.r_[steps[:top], -steps[top:]], "steady": [1]}[way]
                        self.assertTrue(np.all(np.asarray(climb) > 0), (feel, way, phrase, [h[note] for h in hands]))
                    self.assertLessEqual(max(map(max, hands)), piano.CEILING)

    def test_harmony_follows_the_decision(self):
        def played(feel, way, chords=None):
            events = [dict(e, chord=way, feel=feel, chords=chords) if e["play"] == 3 else e for e in EVENTS]
            return [n for n in piano.plan(events, LENGTH, "Scene", density=0, last=False)]

        fall, rise = played("plain", "down"), played("bright", "up")
        self.assertLess(np.mean([n[1] for n in fall[-6:]]), np.mean([n[1] for n in fall[:6]]))
        self.assertGreater(np.mean([n[1] for n in rise[-6:]]), np.mean([n[1] for n in rise[:6]]))
        self.assertTrue(all(9.6 <= n[0] <= 11.9 for n in fall))  # it lands with the movement
        self.assertLess(np.mean([n[1] for n in played("tense", "steady")]), np.mean([n[1] for n in played("bright", "steady")]))
        sour = {c.split(".")[1] for ways in piano.PHRASES["tense"].values() for p in ways for c in p.split()}
        self.assertFalse(sour & {"maj9", "69", "13"})
        own = played("plain", "steady", ["E.m9", "Eb.9#11", "D.maj9"])
        self.assertEqual(list(dict.fromkeys(n[5] for n in own)), ["E.m9", "Eb.9#11", "D.maj9"])

    def test_what_gathers_gathers_from_the_bass_up(self):
        build = [n for n in piano.plan([dict(e, chord="steady") if e["play"] == 2 else e for e in EVENTS], LENGTH, "S", density=0) if n[0] < 6]
        self.assertGreater(build[-1][0] - build[0][0], 1.2)
        self.assertEqual([n[1] for n in build], sorted(n[1] for n in build))
        self.assertLess(build[0][1], 50)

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

    def test_scene_chords_and_rests_win(self):
        notes = piano.plan(EVENTS, LENGTH, "Scene", busy=[0.8], rests=[(14, 21)])
        self.assertFalse([n for n in notes if n[0] < 2.3 or 13 < n[0] < 21])
        part = piano.accompany(EVENTS, LENGTH, "Scene", rests=[(24, 30)], voice=self.voice, voice_rate=24_000)
        self.assertFalse(part[24 * 48_000 : 30 * 48_000].any())


class WatchingTests(unittest.TestCase):
    def test_a_chapter_notes_what_it_shows(self):
        import manim as m

        class Watched(film_tools.Chapter):
            def setup(self):
                self.keys, self.length = {}, 12
                self.words = {"a": [["One,", 0.5, 0.8], ["two", 0.9, 1.2], ["One.", 3.0, 3.4]]}
                self.score, self.shown, self.plays, self.curtain, self.meaning = film_tools.Score(12), [], 0, None, ""

            def construct(self):
                dots = m.VGroup(*[m.Dot([i, 0, 0]) for i in range(3)])
                box, word = m.Square(1.0), film_tools.words("label", 20)
                self.go(0.5, 2, m.LaggedStart(*[m.FadeIn(d) for d in dots], lag_ratio=0.5))
                self.go(3, 1, m.FadeIn(box), m.FadeIn(word))
                self.go(4.5, 1, box.animate.scale(2), shows="it doubles")
                self.go(6, 1, box.animate.shift(2 * m.UP))
                self.go(7.5, 0.5, m.Indicate(word))
                self.go(9, 1, m.FadeOut(dots, box))
                self.leave()

        with m.tempconfig({"dry_run": True, "verbosity": "ERROR", "progress_bar": "none", "frame_rate": 15}):
            scene = Watched()
            scene.render()
        self.assertEqual([e["kind"] for e in scene.shown], ["appear"] * 5 + ["grow", "move", "accent", "leave", "leave"])
        self.assertEqual([e["shows"] for e in scene.shown[4:7]], ["", "it doubles", ""])
        self.assertEqual(scene.shown[4]["what"], "label")
        self.assertEqual((scene.on("a", "one"), scene.on("a", "One", 2)), (0.5, 3.0))
        with self.assertRaisesRegex(ValueError, "does not say 'three'"):
            scene.on("a", "three")
        self.assertAlmostEqual(scene.curtain, 11.2, delta=0.1)
        for e, start in zip(scene.shown, (0.5, 1.0, 1.5), strict=False):
            self.assertAlmostEqual(e["start"], start, delta=0.07)
        self.assertEqual([round(e["x"]) for e in scene.shown[:3]], [0, 1, 2])
        self.assertTrue(scene.shown[4]["text"])
        self.assertGreater(scene.shown[6]["far"], 1)


class SoundLayerTests(unittest.TestCase):
    """The hand-over: what the last layer is told, and what it makes of the answers."""

    CUES = {"duration": 14, "lines": [[1, 4, "It shrinks fast."], [5, 9, "Is that all?"]], "keys": {"a": [1, 4], "b": [5, 9]},
            "words": {"a": [["It", 1, 1.3], ["shrinks", 1.4, 2.2], ["fast.", 2.3, 3]], "b": [["Is", 5, 5.2]]}, "senses": {"a": "a small shock"}}  # fmt: skip
    PICTURE = {"curtain": 13, "own": [], "events": [event(1, 1.5, 2.5, "shrink", shows="the cost falls"), event(2, 6, 6.6, "appear"), event(3, 10, 10.5, "leave")]}

    def test_the_list_joins_words_times_and_meaning(self):
        import sound

        rows = sound.sheet(self.CUES, self.PICTURE)
        self.assertEqual([r["at"] for r in rows], ["a+0.5", "b+1.0", "b+5.0"])
        self.assertEqual((rows[0]["said"], rows[0]["shows"], rows[0]["way"], rows[2]["kind"]), ("It shrinks fast.", "the cost falls", "down", "leave"))
        text = sound.printed("S", rows)
        for part in ("a small shock", "the cost falls", "(pause)"):
            self.assertIn(part, text)
        self.assertIn('at = "a+0.5"', sound.draft([("S", self.CUES, self.PICTURE)]))

    def test_decisions_reach_the_right_event_or_explain_why_not(self):
        import sound

        def choose(**moment):
            return sound.choose("S", self.CUES, self.PICTURE, {"S": {"moments": [moment]}})

        events, feels, problems = choose(at="a+0.6", feel="tense", way="down", why="it falls")
        self.assertEqual(([e.get("chord") for e in events], problems), (["down", None, None], []))
        self.assertEqual(piano.feel_at(3, feels), "tense")
        self.assertEqual(piano.feel_at(7, feels), "open")  # a question hangs by itself, and then the feeling returns
        self.assertEqual(piano.feel_at(11, feels), "tense")
        for moment, complaint in (({"at": "a+0.5"}, "no reason"), ({"at": "z+1", "why": "x"}, "not a line"), ({"at": "a+2.9", "why": "x"}, "nothing happens"),
                                  ({"at": "a+0.5", "why": "x", "feel": "sad"}, "write chords"), ({"at": "a+0.5", "why": "x", "chords": "H.m9"}, "cannot play")):  # fmt: skip
            with self.subTest(complaint):
                self.assertIn(complaint, choose(**moment)[2][0])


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
        notes = "\n".join(voice.pace(200, 3, 58, chapters))
        for text in ("dense", "breathless", "b: a sentence of 50", "a: this gives the viewer a task"):
            self.assertIn(text, notes)

    def test_pauses_are_counted_and_stretched_towards_his_share(self):
        tone = (9000 * np.sin(np.arange(24_000) / 5)).astype("<i2")
        gap = np.zeros(12_000, "<i2")
        found = voice.quiet(np.concatenate([tone, gap, tone, gap[:3_000], tone]).tobytes())
        self.assertEqual(len(found), 1)  # an eighth of a second is no pause
        self.assertAlmostEqual(found[0][0], 1.0, delta=0.04)
        self.assertAlmostEqual(found[0][1], 1.5, delta=0.04)
        self.assertAlmostEqual(voice.stretch(0.22, 78, 4, 6, 10), 1.2)
        self.assertEqual([voice.stretch(0.22, 78, 40, 0, 10), voice.stretch(0.22, 780, 0, 0, 10), voice.stretch(0, 1, 1, 1, 1)], [0.8, 1.4, 1.0])


if __name__ == "__main__":
    unittest.main()
