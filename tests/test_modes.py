"""The two modes: capturing a source, comparing a film with it, and tracing claims. No rendering, no network."""

import contextlib
import io
import json
import sys
import tempfile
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
    """Start from a film that passes, break one thing at a time, and expect exactly that complaint."""

    LINES = [
        ("a", ["b01.1"], [], "How tea cools."),
        ("b", ["b02.1"], [], "Tea cools fast at first."),
        ("c", ["b02.2"], [], "Then it slows down."),
        ("d", ["b04.1"], ["b03"], "Thick keeps heat."),
        ("e", ["b05"], [], "A cup, in minutes. For the thin one, 9."),
        ("f", ["b06.1"], [], "So use a lid."),
    ]

    def setUp(self):
        super().setUp()
        self.film = self.root / "film"
        folder = self.film / "sources/a"
        folder.mkdir(parents=True)
        blocks = source.number([
            {"kind": "heading", "level": 1, "text": "How tea cools"}, {"kind": "paragraph", "text": "Tea cools fast at first. Then it slows down."},
            {"kind": "image", "url": "cups.png"}, {"kind": "caption", "text": "Thick keeps heat."},
            {"kind": "table", "rows": [["Cup", "Minutes"], ["Thin", "9"]]}, {"kind": "paragraph", "text": "So use a lid."}])  # fmt: skip
        data = {"title": "How tea cools", "origin": "https://example.org/tea", "words": 20, "words_in_whole": 20, "blocks": blocks, "sha256": source.digest(blocks)}
        (folder / "source.json").write_text(json.dumps(data))
        (self.film / "film.toml").write_text('title = "Tea"\nfile = "film.py"\nmode = "faithful"\nscenes = ["Tea"]\n')
        (self.film / "film.py").write_text(FILM)
        self.visual = 'what = "two cups"\nlabels = ["thin", "thick"]\norder = "left to right"\nmeaning = "x"\n'
        (self.film / "visuals.toml").write_text(f'[b03]\n{self.visual}drawn_by = "cups"\n')

    def check(self, lines=None, extra=""):
        rows = ['[[chapter]]\nscene = "Tea"']
        for key, refs, shows, text, *more in lines or self.LINES:
            rows.append(f'[[chapter.line]]\nkey = "{key}"\nfrom = {json.dumps(refs)}\nshows = {json.dumps(shows)}\ntext = {json.dumps(text)}')
            rows += [*(['read = "table"'] if key == "e" else []), *more]
        (self.film / "script.toml").write_text(extra + "\n" + "\n".join(rows))
        with contextlib.redirect_stdout(io.StringIO()):
            return fidelity.check(self.film)[1:]

    def swap(self, i, **kw):
        lines = [list(x) for x in self.LINES]
        for name, value in kw.items():
            if name == "more":
                lines[i].append(value)
            else:
                lines[i][{"refs": 1, "shows": 2, "text": 3}[name]] = value
        return lines

    def test_a_complete_film_passes(self):
        self.assertEqual(self.check(), ([], []))
        # One long sentence may be spread over several lines.
        lines = [*self.LINES[:1], ("b", ["b02.1"], [], "Tea cools"), ("b2", ["b02.1"], [], "fast at first."), *self.LINES[2:]]
        self.assertEqual(self.check(lines)[0], [])

    def test_each_kind_of_infidelity_is_named(self):
        L = self.LINES
        cases = {
            "Omitted: b02.2": L[:2] + L[3:],
            "Omitted words": self.swap(1, text="Tea cools at first."),
            "Added words": self.swap(1, text="Tea always cools fast at first."),
            "Added words in Tea.e": self.swap(4, text="A cup, in minutes. For the thin one, 9. For the thick one, 14."),
            "names no source": [*L, ("g", [], [], "Twelve weeks become eight.")],
            "Reordered": [L[0], L[2], L[1], *L[3:]],
            "Added words in Tea.f": [*L, ("g", ["b06.1"], [], "So use a lid.")],
            "not in the source": self.swap(5, refs=["b99"]),
            "Omitted: b03 image": self.swap(3, shows=[]),
            "different sentence": self.swap(4, more='say = "Everything here has been replaced by another thought entirely."'),
        }
        for message, lines in cases.items():
            with self.subTest(message):
                self.assertTrue(any(message in p for p in self.check(lines)[0]), self.check(lines)[0])

    def test_leaving_out_needs_the_user(self):
        cut = '[[leave]]\nfrom = "b06"\nwhy = "too long"\n'
        self.assertTrue(any("without the user" in p for p in self.check(self.LINES[:-1], cut)[0]))
        self.assertEqual(self.check(self.LINES[:-1], cut + "agreed = true\n")[0], [])

    def test_visuals_and_screen_text(self):
        film, visuals = self.film / "film.py", self.film / "visuals.toml"
        cases = [
            (film, FILM.replace('words("thick", 20)', 'words("thick, 12 weeks", 20)'), "Added on screen"),
            (film, FILM.replace('words("thick", 20)', "m.Dot()"), "'thick' is not in film.py"),
            (film, FILM.replace(", cups()", ""), "never uses cups"),
            (film, FILM.replace("m.VGroup(", 'm.Group(m.ImageMobject("sources/a/media/b03.png"), '), "Pasted picture"),
            (visuals, f'[b03]\n{self.visual}drawn_by = "nothing"\n', "is called nothing"),
            (visuals, "", "Look at it"),
        ]
        for path, text, message in cases:
            before = path.read_text()
            path.write_text(text)
            with self.subTest(message):
                self.assertTrue(any(message in p for p in self.check()[0]), self.check()[0])
            path.write_text(before)
        film.write_text(FILM.replace("heading(", 'words(f"{3 * 4} minutes", 20), m.Axes(), heading('))
        self.assertEqual(len(self.check()[1]), 2)

    def test_final_render_and_finish_stop_on_a_mismatch(self):
        self.check(self.LINES[:-1])
        for command in (["render", str(self.film), "--final"], ["finish", str(self.film)]):
            code, out, err = self.run_agent(*command)
            self.assertEqual(code, 1)
            self.assertIn("Omitted: b06.1", out)
            self.assertIn("disagree", err)


class ModeTests(Sandbox):
    def test_new_records_the_mode_and_refuses_guessing(self):
        code, out, _ = self.run_agent("new", "one")
        self.assertIn('mode = "melting-pot"', (Path(out.strip()) / "film.toml").read_text())
        self.assertIn("--mode", self.run_agent("new", "two", "--source", "x.md")[2])
        self.assertIn("exactly one", self.run_agent("new", "two", "--mode", "faithful")[2])
        self.assertFalse((self.root / "home/projects/two").exists())
        self.assertEqual(studio.recorded_mode("ai-native-sdlc"), "melting-pot")

    def test_a_faithful_draft_is_already_complete_and_in_order(self):
        page = self.root / "tea.md"
        page.write_text('# Tea "cools"\n\nFast at first. Then slow.\n\n## Cups\n\n- Thin.\n- Thick.\n\n| Cup | Min |\n|---|---|\n| Thin | 9 |\n\n## 2 lids\n\nUse one.\n')
        code, out, err = self.run_agent("new", "tea", "--mode", "faithful", "--source", str(page))
        self.assertEqual((code, err), (0, ""))
        root = Path(out.splitlines()[0])
        self.assertEqual(json.loads((root / "sources/a/source.json").read_text())["title"], 'Tea "cools"')
        self.assertTrue((root / "jazz_piano.py").is_file())
        code, out, _ = self.run_agent("check", "tea")
        self.assertEqual(code, 0, out)
        self.assertIn("one source", self.run_agent("capture", "tea", str(page))[2])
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
