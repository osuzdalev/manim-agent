"""Independent model, timing, correspondence and sound checks for the original films."""

import itertools
import json
import re
import sys
import tomllib
import unittest
from math import comb
from pathlib import Path

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
FILMS = SKILL / "assets/films"
sys.path.insert(0, str(FILMS))
sys.path.insert(0, str(SKILL / "assets/starter"))
import beats
import film_tools
import mirror
import paths
import scenes
import sunflower
import tower


class PaletteTests(unittest.TestCase):
    def test_defaults_match_the_settings_file(self):
        shipped = tomllib.loads((SKILL / "assets/config.toml").read_text(encoding="utf-8"))["palette"]
        self.assertEqual(film_tools.PALETTE, shipped)

    def test_every_colour_is_readable_on_black(self):
        for name, value in film_tools.PALETTE.items():
            if isinstance(value, str) and name != "deep":
                x = np.array([int(value[i : i + 2], 16) for i in (1, 3, 5)]) / 255
                light = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722]
                self.assertGreater((light + 0.05) / 0.05, 5.5, name)

    def test_films_use_no_faded_shades(self):
        for path in (*FILMS.rglob("*.py"), *(SKILL / "assets/template").glob("*.py"), *(SKILL / "assets/starter").glob("*.py")):
            faded = re.findall(r"\bm\.(?:YELLOW\w*|(?:BLUE|GREEN|RED|TEAL|GOLD|PURPLE|MAROON)_[AB])\b", path.read_text(encoding="utf-8"))
            self.assertEqual(faded, [], path.name)


class OpticalTests(unittest.TestCase):
    def setUp(self):
        self.p = mirror.boundary(np.linspace(0, 2 * np.pi, 721))

    def test_constant_sum_and_incidence(self):
        incident = self.p - mirror.A
        outgoing = mirror.B - self.p
        first = np.linalg.norm(incident, axis=1)
        last = np.linalg.norm(outgoing, axis=1)
        np.testing.assert_allclose(first + last, 2 * mirror.MAJOR, atol=1e-12)
        i, o = incident / first[:, None], outgoing / last[:, None]
        n = mirror.outward(self.p)
        reflected = i - 2 * (i * n).sum(axis=1, keepdims=True) * n
        np.testing.assert_allclose(reflected, o, atol=1e-12)

    def test_intermediate_positions_use_distance(self):
        for d in np.linspace(0, 2 * mirror.MAJOR, 37):
            loc = mirror.at_distance(self.p, d)
            first = np.linalg.norm(self.p - mirror.A, axis=1)
            traveled = np.where(
                d < first,
                np.linalg.norm(loc - mirror.A, axis=1),
                first + np.linalg.norm(loc - self.p, axis=1),
            )
            np.testing.assert_allclose(traveled, d, atol=1e-12)
        np.testing.assert_allclose(mirror.at_distance(self.p[4], -2), mirror.A)
        np.testing.assert_allclose(mirror.at_distance(self.p[4], 99), mirror.B)


class PatternTests(unittest.TestCase):
    def test_two_families_partition_the_actual_seeds(self):
        for k, expected, angle in [(21, 8, 7.66), (34, 13, -4.74)]:
            turns, drift = sunflower.shift_for(k)
            self.assertEqual(turns, expected)
            self.assertAlmostEqual(np.degrees(drift), angle, places=2)
            reached = []
            for n in range(k):
                ids = np.arange(n, sunflower.N, k)
                reached.extend(ids.tolist())
                np.testing.assert_allclose(
                    sunflower.arm(n, k, np.arange(len(ids))), sunflower.seed(ids), atol=1e-11
                )
            self.assertEqual(sorted(reached), list(range(sunflower.N)))

    def test_zoom_keeps_every_seed_within_safe_area(self):
        flower = sunflower.Disk()
        for count in (5, 6, 9.5, 14, 28, 53, 144, sunflower.N):
            flower.grow(count)
            points = flower.get_all_points()
            self.assertTrue(np.all(np.abs(points[:, 0]) < 6.7))
            self.assertTrue(np.all(np.abs(points[:, 1]) < 3.64))

    def test_radius_and_slope_on_both_rulings(self):
        phases = np.linspace(0, 2 * np.pi, 89)
        for hand in (1, -1):
            lo, before = tower.endpoints(phases, 0, hand)
            after_lo, hi = tower.endpoints(phases, tower.TWIST, hand)
            np.testing.assert_allclose(lo, after_lo, atol=1e-12)
            np.testing.assert_allclose(lo[:, :2], before[:, :2], atol=1e-12)
            for t in np.linspace(-1, 1, 17):
                p = tower.section(t, hand, phases)
                np.testing.assert_allclose(p, ((1 - t) * lo + (1 + t) * hi) / 2, atol=1e-12)
                r = np.linalg.norm((p - tower.C)[:, :2], axis=1)
                np.testing.assert_allclose(r, tower.radius(t), atol=1e-12)
                np.testing.assert_allclose(p[:, 2], tower.H * t, atol=1e-12)
        self.assertAlmostEqual(tower.radius(0), 1)
        self.assertAlmostEqual(tower.radius(1), 2)

    def test_slope_and_limit_are_distinct(self):
        for h in (1, 0.5, 0.1, 0.01, 1e-5):
            self.assertAlmostEqual(scenes.slope(h), ((1 + h) ** 2 - 1) / h, places=8)
        with self.assertRaises(ValueError):
            scenes.slope(0)

    def test_path_counts_agree_with_explicit_enumeration(self):
        for n, row in enumerate(paths.rows(7)):
            by_endpoint = paths.routes(n)
            self.assertEqual(row, [comb(n, j) for j in range(n + 1)])
            self.assertEqual(row, list(map(len, by_endpoint)))
            self.assertEqual(len(set(itertools.chain(*by_endpoint))), 2**n)
            for j, words in enumerate(by_endpoint):
                for word in words:
                    np.testing.assert_allclose(paths.route(word)[-1], paths.vertex(n, j))
        self.assertEqual(list(paths.rows())[-1], [1, 4, 6, 4, 1])


class SoundTests(unittest.TestCase):
    def test_mixdown_copies_no_note_to_the_wrong_time(self):
        import tempfile
        import wave

        with tempfile.TemporaryDirectory() as root:
            stem = Path(root) / "voice.wav"
            mix = Path(root) / "mix.wav"
            voice = np.zeros(24000, dtype="<i2")
            voice[12000:14000] = 1000
            with wave.open(str(stem), "wb") as file:
                file.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
                file.writeframes(voice.tobytes())
            score = film_tools.Score(1)
            score.harmony(0.05, (50, 57), duration=0.25)
            before = score.samples.copy()
            score.write_wav(mix, stem, under_voice=0.3)
            with wave.open(str(mix)) as file:
                self.assertEqual((file.getnchannels(), file.getframerate()), (2, 48000))
                x = np.frombuffer(file.readframes(48000), dtype="<i2").reshape(-1, 2)
            self.assertTrue((x[24500] == 1000).all())
            self.assertFalse(x[21000].any())
            np.testing.assert_array_equal(x[:20000], np.rint(before[:20000] * 0.3 * 32767).astype("<i2"))
            np.testing.assert_array_equal(score.samples, before)
            with self.assertRaises(FileExistsError):
                score.write_wav(mix, stem)

    def test_waves_and_vectors_agree(self):
        t = np.linspace(0, 4, 12001)
        for _, diff in beats.REAL_TIME:
            complex_sum = 1 + np.exp(2j * np.pi * diff * t)
            np.testing.assert_allclose(abs(complex_sum) / 2, beats.amplitude(t, diff), atol=1e-12)
            waveform = (np.exp(2j * np.pi * beats.BASE * t) * complex_sum).imag
            np.testing.assert_allclose(waveform, beats.pair(t, diff), atol=1e-11)
            self.assertAlmostEqual(beats.amplitude(0.5 / diff, diff), 0)
            self.assertAlmostEqual(beats.amplitude(1 / diff, diff), 1)

    def test_every_chord_gains_a_voice_without_a_volume_jump(self):
        score = paths.music()
        self.assertEqual(len(paths.ROW_CUES), len(list(paths.rows())))
        levels = []
        for n, start in enumerate(paths.ROW_CUES, 1):
            offset = round(start * score.rate)
            sig = score.samples[offset : offset + score.rate // 2].mean(axis=1)
            levels.append(np.sqrt(np.mean(sig**2)))
            t = np.arange(len(sig)) / score.rate
            powers = []
            for midi in paths.PIANO:
                f = 440 * 2 ** ((midi - 69) / 12)
                powers.append(abs(np.mean(sig * np.exp(-2j * np.pi * f * t))))
            self.assertTrue(all(v > 0.012 for v in powers[:n]), powers)
            self.assertTrue(all(v < 0.005 for v in powers[n:]), powers)
        self.assertLess(max(levels) / min(levels), 1.32)
        self.assertLess(np.abs(score.samples).max(), 0.8)

    def test_score_is_deterministic(self):
        s = film_tools.Score(1)
        s.harmony(0.12, (48, 55, 62))
        second = film_tools.Score(1)
        second.harmony(0.12, (48, 55, 62))
        self.assertTrue(np.array_equal(s.samples, second.samples))
        self.assertFalse(s.samples[:5000].any())
        with self.assertRaises(ValueError):
            s.harmony(0.5, ())
        with self.assertRaises(ValueError):
            s.mix(-1, np.ones(10))

    def test_scripts_and_audio_have_the_same_clock(self):
        for module, name in [
            (mirror, "EllipticMirror"),
            (sunflower, "SunflowerTurns"),
            (beats, "HearingBeats"),
            (tower, "StraightLines"),
            (paths, "PathsToTheMiddle"),
        ]:
            with self.subTest(scene=name):
                cues = json.loads((FILMS / f"{name}.json").read_text())
                self.assertEqual(module.DURATION, cues["duration"])
                last = 0
                for lo, hi, text in cues["lines"]:
                    self.assertTrue(last <= lo < hi <= module.DURATION)
                    self.assertTrue(text)
                    last = hi
                s = module.music()
                self.assertEqual(s.samples.shape, (round(module.DURATION * s.rate), 2))
                self.assertTrue(np.all(np.isfinite(s.samples)))
                self.assertGreater(np.abs(s.samples).max(), 0.01)
                self.assertLess(np.abs(s.samples).max(), 0.82)
