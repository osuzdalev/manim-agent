"""The two modes: capturing a source, comparing a film with it, and tracing claims. No rendering, no network."""

import contextlib
import io
import json
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from test_agent import Sandbox

SKILL = Path(__file__).resolve().parents[1] / "plugins/manim-agent/skills/manim"
sys.path.insert(0, str(SKILL / "scripts"))
import fidelity
import source
import studio

PAGE = """<!doctype html><html><head><title>Site | Tea</title><style>@keyframes spin{}</style></head><body>
<nav>Home <a href="/">Menu</a></nav><main><header>By Ada</header><h1>How tea cools</h1>
<p>Tea cools <b>fast</b> at first. Then it slows down, e.g. after ten minutes.</p>loose words
<h2>Three cups</h2><p>We tried three cups &amp; wrote it down:</p>
<ul><li>A thin cup.</li><li>A thick cup.<ul><li>With a lid.</li></ul></li></ul>
<figure><img src="cups.png" alt="Cups" width="600"><figcaption>Thick keeps heat.</figcaption></figure>
<table><tr><th>Cup</th><th>Minutes</th></tr><tr><td>Thin</td><td>9</td></tr></table>
<blockquote><p>Heat always leaves.</p></blockquote><pre><code>def cool(t):
    return t - 1</code></pre>
<svg width="16" height="16"><path d="M0 0"/></svg>
<svg viewBox="0 0 300 200"><text>steam</text><circle r="4"><animate attributeName="r"/></circle></svg>
<video><source src="cool.mp4"></video><iframe src="https://example.org/x" title="Try it"></iframe>
<p>So use a lid.</p></main><footer>Cookies</footer></body></html>"""

FILM = '''"""Tea."""
import manim as m
from film_tools import Chapter, heading, words


def cups():
    return m.VGroup(words("thin", 20), words("thick", 20))


class Tea(Chapter):
    def construct(self):
        self.go(self.at("a", 0.1), 1, m.FadeIn(heading("How tea cools"), cups()))
'''


def fake(url):
    return (b"not a real picture", "image/png", "utf-8") if url.endswith(".png") else (b"x", "video/mp4", "utf-8")


class CaptureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def capture(self, text, name="page.html", **kw):
        (self.root / name).write_text(text, encoding="utf-8")
        with patch("source.fetch", side_effect=fake), patch("source.local_or", side_effect=lambda get: fake):
            return source.capture(str(self.root / name), self.root / "out", **kw)

    def test_html_keeps_everything_in_order(self):
        data, problems = self.capture(PAGE)
        kinds = [b["kind"] for b in data["blocks"]]
        self.assertEqual(kinds, ["paragraph", "heading", "paragraph", "paragraph", "heading", "paragraph", "item", "item", "item", "image", "caption",
                                 "table", "quote", "code", "animation", "video", "embed", "paragraph"])  # fmt: skip
        by = {b["id"]: b for b in data["blocks"]}
        self.assertEqual(by["b03"]["parts"], ["Tea cools fast at first.", "Then it slows down, e.g. after ten minutes."])
        self.assertEqual(by["b04"]["text"], "loose words")
        self.assertEqual(by["b06"]["text"], "We tried three cups & wrote it down:")
        self.assertEqual(by["b12"]["parts"], ["Cup | Minutes", "Thin | 9"])
        self.assertEqual(by["b14"]["text"], "def cool(t):\n    return t - 1")
        self.assertEqual((by["b15"]["words"], data["icons_skipped"]), ("steam", 1))
        self.assertIn("Cookies", " ".join(data["text_skipped"]) + "Cookies")
        self.assertEqual(data["css_animations"], ["spin"])
        self.assertTrue(any("browser" in p for p in problems))
        self.assertTrue((self.root / "out" / by["b10"]["file"]).is_file())

    def test_markdown_gives_the_same_words(self):
        text = "# How tea cools\n\nTea cools **fast** at `first`. Then\nit [slows](http://x.y).\n\n- A thin cup.\n- A thick\n  cup.\n\n![Cups](cups.png)\n\n| Cup | Minutes |\n| --- | --- |\n| Thin | 9 |\n\n> Heat leaves.\n\n```py\n# not a heading\n```\n"
        data, _ = self.capture(text, "page.md")
        self.assertEqual([b["kind"] for b in data["blocks"]], ["heading", "paragraph", "item", "item", "image", "table", "quote", "code"])
        self.assertEqual(data["blocks"][1]["parts"], ["Tea cools fast at first.", "Then it slows."])
        self.assertEqual(data["blocks"][3]["text"], "A thick cup.")

    def test_section_tampering_and_refusals(self):
        data, _ = self.capture(PAGE, only="three cups")
        self.assertEqual((data["blocks"][0]["id"], data["blocks"][0]["text"]), ("b05", "Three cups"))
        self.assertLess(data["words"], data["words_in_whole"])
        path = self.root / "out/source.json"
        path.write_text(path.read_text().replace("A thin cup", "A nice cup"))
        with self.assertRaisesRegex(ValueError, "edited"):
            source.load(self.root / "out")
        with self.assertRaisesRegex(ValueError, "Already"):
            source.capture("x", self.root / "out")
        with self.assertRaisesRegex(ValueError, "Three cups"):
            source.section(data["blocks"], "Four cups")

    def test_lottie_is_described(self):
        path = self.root / "a.json"
        path.write_text(json.dumps({"fr": 10, "ip": 0, "op": 30, "layers": [
            {"nm": "ball", "ip": 0, "op": 30, "ks": {"p": {"a": 1, "k": [{"t": 5}, {"t": 20}]}}}]}))  # fmt: skip
        self.assertEqual(source.lottie(path)[1], "ball: on screen 0.00-3.00 s, moves 0.50-2.00 s")


class FaithfulTests(Sandbox):
    """The outline keeps the argument in view. It advises and never blocks."""

    OUTLINE = """[[point]]
id = "p1"
says = "Tea cools fast at first."
[[point]]
id = "p2"
says = "A thick cup keeps heat."
punchline = "Thick keeps heat."
pictures = ["b03"]
shown_as = "Two cups, left thin and right thick"
"""

    def check(self, points, outline=OUTLINE):
        film = self.root / "film"
        film.mkdir(exist_ok=True)
        (film / "film.toml").write_text('title = "Tea"\nfile = "film.py"\nmode = "faithful"\nscenes = ["Tea"]\n')
        (film / "outline.toml").write_text(outline)
        rows = [f'[[chapter.line]]\nkey = "k{i}"\npoint = "{p}"\ntext = "Told in our own words."' for i, p in enumerate(points)]
        (film / "script.toml").write_text('[[chapter]]\nscene = "Tea"\n' + "\n".join(rows))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            _, problems, notes = fidelity.check(film)
        self.assertEqual(problems, [])
        return notes, out.getvalue()

    def test_own_words_are_fine_when_the_points_are_kept(self):
        notes, out = self.check(["p1", "p1", "p2"])
        self.assertEqual(notes, [])
        self.assertIn("Thick keeps heat.", out)

    def test_missing_moved_and_unseen_are_mentioned(self):
        for message, notes in {
            "No line tells p2": self.check(["p1"])[0],
            "goes back to p1": self.check(["p2", "p1"])[0],
            "not in outline.toml": self.check(["p1", "p2", "p9"])[0],
            "how the film rebuilds it": self.check(["p1", "p2"], self.OUTLINE.replace("shown_as", "# "))[0],
            "no points yet": self.check(["p1"], "")[0],
        }.items():
            with self.subTest(message):
                self.assertTrue(any(message in n for n in notes), notes)


class ModeTests(Sandbox):
    def test_new_records_the_mode_and_refuses_guessing(self):
        code, out, _ = self.run_agent("new", "one")
        self.assertIn('mode = "melting-pot"', (Path(out.strip()) / "film.toml").read_text())
        self.assertIn("--mode", self.run_agent("new", "two", "--source", "x.md")[2])
        self.assertIn("exactly one", self.run_agent("new", "two", "--mode", "faithful")[2])
        self.assertFalse((self.root / "home/projects/two").exists())
        self.assertEqual(studio.recorded_mode("ai-native-sdlc"), "melting-pot")

    def test_a_faithful_film_starts_from_an_outline(self):
        page = self.root / "tea.md"
        page.write_text('# Tea "cools"\n\nFast at first. Then slow.\n\n## Cups\n\n- Thin.\n- Thick.\n\n![Cups](cups.png)\n')
        with patch("source.local_or", side_effect=lambda get: fake):
            code, out, err = self.run_agent("new", "tea", "--mode", "faithful", "--source", str(page))
        self.assertEqual((code, err), (0, ""))
        root = Path(out.splitlines()[0])
        points = tomllib.loads((root / "outline.toml").read_text())["point"]
        self.assertEqual([p["heading"] for p in points], ['Tea "cools"', "Cups"])
        self.assertEqual(points[1]["pictures"], ["b06"])
        film = tomllib.loads((root / "film.toml").read_text())
        self.assertEqual((film["title"], film["mode"]), ('Tea "cools"', "faithful"))
        self.assertEqual(self.run_agent("check", "tea")[0], 0)
        self.assertEqual(self.run_agent("new", "bad", "--mode", "faithful", "--source", str(self.root / "missing.md"))[0], 1)
        self.assertFalse((self.root / "home/projects/bad").exists())

    def test_an_unknown_mode_is_named(self):
        with self.assertRaisesRegex(ValueError, "faithful"):
            fidelity.mode_of({"mode": "loyal"})


class MeltingPotTests(Sandbox):
    PLAN = """question = "Why do stars set early?"
[[claim]]
id = "turn"
text = "One turn takes 23 hours and 56 minutes."
from = "a:b01.1"
[[claim]]
id = "gap"
text = "The gap is 4 minutes."
from = "a:b01.2"
needs = "turn"
worked_out = "24 h - 23 h 56 min"
"""
    SCRIPT = """[[chapter]]
scene = "Tea"
[[chapter.line]]
key = "a"
role = "question"
text = "How long is one turn?"
[[chapter.line]]
key = "b"
claims = ["turn"]
text = "23 hours and 56 minutes."
[[chapter.line]]
key = "c"
claims = ["gap"]
text = "That leaves 4 minutes."
"""

    def setUp(self):
        super().setUp()
        page = self.root / "a.md"
        page.write_text("One turn takes 23 hours and 56 minutes. The rest of the day follows.\n")
        self.run_agent("new", "pot", "--mode", "melting-pot", "--source", str(page))
        self.film = self.root / "home/projects/pot"
        self.head = (self.film / "sources.toml").read_text().split("[[source]]")[1]
        (self.film / "film.py").write_text(FILM)
        (self.film / "film.toml").write_text('title = "T"\nfile = "film.py"\nmode = "melting-pot"\nscenes = ["Tea"]\n')

    def check(self, plan=PLAN, script=SCRIPT):
        (self.film / "sources.toml").write_text(plan + "\n[[source]]" + self.head)
        (self.film / "script.toml").write_text(script)
        with contextlib.redirect_stdout(io.StringIO()):
            return fidelity.check(self.film)[1:]

    def test_a_traced_film_passes(self):
        self.assertEqual(self.check(), ([], []))

    def test_each_loose_end_is_named(self):
        P, S = self.PLAN, self.SCRIPT
        order = S.replace('["turn"]', '["x"]').replace('["gap"]', '["turn"]').replace('["x"]', '["gap"]').replace("23 hours and 56", "4").replace("leaves 4", "leaves 56")
        cases = {
            "one question": (P.replace("Why do stars set early?", ""), S),
            "has 4, which its source does not": (P.replace("worked_out", "# "), S),
            "not in that source": (P.replace("b01.2", "b07.2"), S),
            "not a [[source]]": (P.replace('"a:b01.2"', '"z:b01.2"'), S),
            "has no source": (P.replace('from = "a:b01.2"', ""), S),
            "disputed": (P + 'disputed_by = "a:b01.2"\n', S),
            "names no claim and has no role": (P, S.replace('claims = ["gap"]', "")),
            "says 7": (P, S.replace("leaves 4", "leaves 7")),
            "before turn": (P, order),
            "nothing on screen": (P, S.replace('claims = ["gap"]', 'role = "illustration"')),
            "No line asks": (P, S.replace("turn?", "turn.")),
        }
        for message, (plan, script) in cases.items():
            with self.subTest(message):
                self.assertTrue(any(message in p for p in self.check(plan, script)[0]), self.check(plan, script)[0])


if __name__ == "__main__":
    unittest.main()
