"""The command, its settings and its file handling. No rendering, no network, no voice model."""

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import tomllib
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/manim-agent"
SKILL = PLUGIN / "skills/manim"
sys.path.insert(0, str(SKILL / "scripts"))
import agent
import finish
import settings
import setup_runtime
import studio
import voice


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        env = patch.dict(os.environ, {"MANIM_AGENT_HOME": str(self.root / "home"), "HOME": str(self.root)})
        env.start()
        self.addCleanup(env.stop)
        (self.root / "home/projects").mkdir(parents=True)

    def run_agent(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = agent.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def user_config(self, text):
        (self.root / "home/config.toml").write_text(text)


class SettingsTests(Sandbox):
    def test_film_overrides_user_overrides_default(self):
        self.user_config('[voice]\nname = "af_heart"\nspeed = 1\n[style]\ntone = "Dry"\n')
        film = self.root / "film"
        film.mkdir()
        (film / "film.toml").write_text('title = "T"\nfile = "f.py"\nscenes = ["A"]\n[voice]\nname = "bm_george"\n')
        result = settings.load(film)
        self.assertEqual((result["voice"]["name"], result["voice"]["speed"], result["style"]["tone"]), ("bm_george", 1, "Dry"))
        self.assertEqual(settings.load()["voice"]["name"], "af_heart")
        self.assertEqual(result["render"]["width"], 1920)

    def test_mistakes_are_named(self):
        cases = {
            "[voice]\nnam = 'x'": "voice.nam", "[music]\nx = 1": "music", "[render]\nfps = 'fast'": "render.fps",
            "[voice]\nengine = 'cloud'": "voice.engine", "[voice]\nengine = 'command'": "out", "[voice": "not valid TOML",
        }  # fmt: skip
        for text, message in cases.items():
            self.user_config(text)
            with self.subTest(text), self.assertRaisesRegex(ValueError, re.escape(message)):
                settings.load()


    def test_palette_can_change_and_is_checked(self):
        self.user_config('[palette]\nfocus = "#ffaa00"\narea = 1\n')
        palette = settings.load()["palette"]
        self.assertEqual((palette["focus"], palette["area"], palette["main"]), ("#ffaa00", 1, "#4FBBDE"))
        for text, message in {'focus = "yellow"': "palette.focus", "tint = 1.5": "palette.tint", 'blue = "#0000FF"': "palette.blue"}.items():
            self.user_config(f"[palette]\n{text}")
            with self.subTest(text), self.assertRaisesRegex(ValueError, re.escape(message)):
                settings.load()


class ProjectTests(Sandbox):
    def test_every_example_is_complete_and_clean(self):
        for example in studio.EXAMPLES:
            with self.subTest(example):
                code, out, err = self.run_agent("new", f"x-{example}", "--example", example, "--title", 'My "film": é')
                self.assertEqual((code, err), (0, ""))
                root = Path(out.strip())
                title, file, scenes = agent.film(root)
                self.assertEqual(title, 'My "film": é')
                source = file.read_text()
                self.assertTrue(all(f"class {s}(" in source for s in scenes))
                self.assertTrue((root / "film_tools.py").is_file())
                self.assertFalse([p for p in root.rglob("*") if p.suffix in (".mp4", ".wav", ".pyc")])

    def test_names_cannot_escape_or_overwrite(self):
        for name in ("../x", "a/b", ".hidden"):
            self.assertEqual(self.run_agent("new", name)[0], 1)
        self.assertEqual(self.run_agent("new", "one")[0], 0)
        self.assertEqual(self.run_agent("new", "one")[0], 1)

    def test_clean_removes_only_work(self):
        self.run_agent("new", "one")
        project = self.root / "home/projects/one"
        (project / ".work/draft").mkdir(parents=True)
        (project / ".work/draft/a.mp4").write_bytes(b"x" * 10)
        self.run_agent("clean", "--dry-run")
        self.assertTrue((project / ".work").is_dir())
        self.run_agent("clean")
        self.assertFalse((project / ".work").exists())
        self.assertTrue((project / "film.py").is_file())

    def test_finish_refuses_missing_and_stale_scenes(self):
        self.run_agent("new", "one")
        project = self.root / "home/projects/one"
        self.assertIn("words or the voice have changed", self.run_agent("finish", "one")[2])
        options = settings.load(project)
        _, file, scenes = agent.film(project)
        for scene in scenes:
            folder = project / ".work/final" / scene
            folder.mkdir(parents=True)
            (folder / "render.json").write_text(json.dumps(studio.fingerprint(project, file, scene, options)))
        for command in ("sound", "finish"):  # a layer refuses while one before it is out of date
            self.assertIn("words or the voice have changed", self.run_agent(command, "one")[2])
        (project / ".work/voice").mkdir()
        (project / ".work/voice/stamp").write_text(agent.voice_stamp(project, options))
        file.write_text(file.read_text() + "\n# edited\n")
        self.assertIn("changed after its final render", self.run_agent("finish", "one")[2])
        self.assertFalse((self.root / "Movies").exists())

    def test_status_names_the_next_layer(self):
        self.run_agent("new", "one")
        out = self.run_agent("status", "one")[1]
        self.assertIn("✓ 1 words", out)
        self.assertIn("Next: manim-agent voice one", out)

    def test_render_checks_scene_names_and_location(self):
        self.run_agent("new", "one")
        self.assertIn("Not in film.toml", self.run_agent("render", "one", "Nope")[2])
        file = self.root / "home/projects/one/film.py"
        with patch("studio.subprocess.run") as runner:
            with self.assertRaisesRegex(ValueError, "No class"):
                studio.render(file, "Nope", file.parent / ".work/x", settings.load())
            with self.assertRaisesRegex(ValueError, ".work"):
                studio.render(file, "TheGuess", self.root / "elsewhere", settings.load())
            runner.assert_not_called()


class VoiceTests(Sandbox):
    def project(self):
        self.run_agent("new", "one")
        return self.root / "home/projects/one"

    def test_timeline_follows_the_measured_voice_and_reuses_lines(self):
        root, calls = self.project(), []

        def read(text):
            calls.append(text)
            return np.full(24_000, 900, "<i2").tobytes()  # each line lasts a second

        options = settings.load(root)
        with contextlib.redirect_stdout(io.StringIO()):
            voice.build(root, options, None, read)
            count = len(calls)
            script = root / "script.toml"
            script.write_text(script.read_text().replace("Then seven.", "And seven."))
            voice.build(root, options, None, read)
        self.assertEqual((count, len(calls)), (5, 6))
        self.assertEqual(json.loads((root / "TheCorner.json").read_text())["senses"], {"why": "the reason, at last"})
        sheet = json.loads((root / "TheGuess.json").read_text())
        self.assertEqual(sheet["keys"], {"add": [0.6, 1.61], "look": [2.21, 3.22]})
        with wave.open(str(root / ".work/voice/TheGuess.wav")) as audio:
            pcm = np.frombuffer(audio.readframes(audio.getnframes()), "<i2")
        self.assertEqual(len(pcm), round(sheet["duration"] * 24_000))
        self.assertFalse(pcm[: round(0.6 * 24_000)].any())
        self.assertTrue(pcm[round(0.6 * 24_000) : round(1.6 * 24_000)].all())
        self.assertEqual(len(list((root / ".work/voice/lines").glob("*.pcm"))), 5)

    def test_silent_and_custom_engines(self):
        root = self.project()
        make = "import sys,wave,array\nw=wave.open(sys.argv[1],'wb')\nw.setparams((1,2,16000,0,'NONE',''))\nw.writeframes(array.array('h',[8000,-8000]*8000).tobytes())"
        for engine, command in (("none", []), ("command", [sys.executable, "-c", make, "{out}", "{text}"])):
            options = settings.load(root)
            options["voice"] |= {"engine": engine, "command": command}
            with self.subTest(engine), contextlib.redirect_stdout(io.StringIO()):
                voice.build(root, options, None)
                self.assertEqual((root / ".work/voice/TheGuess.wav").exists(), engine == "command")
                a, b = json.loads((root / "TheGuess.json").read_text())["keys"]["add"]
                self.assertAlmostEqual(b - a, 1.0 if engine == "command" else 4.66, delta=0.15)

    def test_script_mistakes(self):
        path = self.root / "script.toml"
        line = '[[chapter.line]]\nkey = "a"\ntext = "Hi"\n'
        for text in ("", '[[chapter]]\nscene = "A"\n', f'[[chapter]]\nscene = "A b"\n{line}', f'[[chapter]]\nscene = "A"\n{line}{line}'):
            path.write_text(text)
            with self.subTest(text), self.assertRaises(ValueError):
                voice.read_script(path)


class SetupTests(Sandbox):
    def test_plan_comes_before_any_change(self):
        home = self.root / "fresh"
        with patch.dict(os.environ, {"MANIM_AGENT_HOME": str(home)}), patch("setup_runtime.subprocess.run") as runner:
            runner.return_value.returncode, runner.return_value.stdout = 0, ""
            code, out, _ = self.run_agent("setup", "--dry-run", "--client", "none")
            self.assertEqual(code, 0)
            self.assertIn("kokoro-v1.0.onnx", out)
            with patch("sys.stdin.isatty", return_value=False):
                self.assertEqual(self.run_agent("setup", "--client", "none")[0], 1)
            self.assertFalse(home.exists())

    def notes(self, *, asked, brew=None, machine="arm64"):
        """What setup asks for on a Mac where only these commands answer."""
        with patch("setup_runtime.sys.platform", "darwin"), patch("setup_runtime.platform.machine", return_value=machine), patch(
            "setup_runtime.ask", side_effect=lambda *c: asked.get(c[0])
        ), patch(
            "setup_runtime.shutil.which", side_effect=lambda name, path=None: brew if name == "brew" else name
        ):  # fmt: skip
            return setup_runtime.system_notes()

    def test_a_ready_mac_needs_nothing(self):
        ready = {"pkg-config": "/opt/homebrew/Cellar/cairo/1/lib", "xcode-select": "/x"}
        self.assertEqual(self.notes(asked=ready, brew="/opt/homebrew/bin/brew"), ([], [], []))

    def test_a_new_mac_is_told_what_comes_first(self):
        install, _, first = self.notes(asked={"sw_vers": "13.6"})
        self.assertEqual(install, [])
        self.assertEqual([w in " ".join(first) for w in ("Install Homebrew", "xcode-select --install", "macOS 14")], [True] * 3)

    def test_rosetta_and_intel_homebrew(self):
        tools = {"xcode-select": "/x", setup_runtime.SYSCTL: "1"}
        install, _, first = self.notes(asked=tools, brew="/opt/homebrew/bin/brew", machine="x86_64")
        self.assertEqual((install, first), ([["arch", "-arm64", "brew", "install", "cairo", "pkg-config"]], []))
        intel = tools | {"pkg-config": "/usr/local/Cellar/cairo/1/lib"}
        install, _, first = self.notes(asked=intel, brew="/usr/local/bin/brew")
        self.assertEqual(install, [])
        self.assertIn("for Intel Macs", first[0])

    def test_setup_stops_before_changing_anything_when_something_must_come_first(self):
        home = self.root / "fresh"
        with patch.dict(os.environ, {"MANIM_AGENT_HOME": str(home)}), patch("setup_runtime.system_notes", return_value=([], [], ["Install X"])):
            code, out, err = self.run_agent("setup", "--yes", "--no-voice", "--client", "none")
        self.assertEqual((code, home.exists()), (1, False))
        self.assertIn("First: Install X", out)
        self.assertIn("Nothing was changed", err)

    def test_tools_are_found_with_the_short_path_of_a_desktop_app(self):
        (self.root / ".local/bin").mkdir(parents=True)
        with patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            settings.find_tools()
            settings.find_tools()
            path = os.environ["PATH"].split(":")
        self.assertEqual(path[:2], ["/usr/bin", "/bin"])
        self.assertEqual(path.count(str(self.root / ".local/bin")), 1)

    def test_a_small_latex_is_explained(self):
        import check

        tools = self.root / "tools"
        tools.mkdir()
        for name, body in (("latex", "echo \"! LaTeX Error: File 'standalone.cls' not found.\" > \"$MEDIA/x.log\"; exit 1"), ("dvisvgm", "")):
            (tools / name).write_text(f"#!/bin/sh\n{body}\n")
            (tools / name).chmod(0o755)
        path = {"PATH": f"{tools}:/usr/bin:/bin", "MEDIA": str(self.root)}
        with patch.dict(os.environ, path), check.m.tempconfig({"media_dir": str(self.root), "verbosity": "CRITICAL"}):
            message = check.latex()
            (tools / "dvisvgm").unlink()
            without = check.latex()
        self.assertIn("standalone.cls", message)
        self.assertIn("tlmgr install standalone", message)
        self.assertIn("without dvisvgm", without)

    def test_setup_without_a_voice_makes_silent_films(self):
        for spoken, engine in ((True, "kokoro"), (False, "none")):
            setup_runtime.write_config(self.root / "home/config.toml", spoken)
            self.assertEqual(settings.load()["voice"]["engine"], engine)

    def test_never_adopts_or_removes_a_foreign_folder(self):
        (self.root / "home/notes.txt").write_text("mine")
        self.assertIn("not a Manim Agent folder", self.run_agent("setup", "--yes")[2])
        self.assertIn("not a Manim Agent folder", self.run_agent("uninstall", "--everything")[2])
        self.assertTrue((self.root / "home/notes.txt").is_file())

    def test_uninstall_keeps_settings_and_projects(self):
        home = self.root / "home"
        (home / setup_runtime.MARK).write_text("x")
        self.user_config("")
        for name in ("render", "voice", "app", "bin"):
            (home / name).mkdir()
        self.assertEqual(self.run_agent("uninstall")[0], 0)
        self.assertEqual({p.name for p in home.iterdir()}, {"projects", "config.toml", setup_runtime.MARK})

    def test_a_bad_download_is_not_kept(self):
        (self.root / "home/voice").mkdir()
        with patch("setup_runtime.urllib.request.urlopen", return_value=io.BytesIO(b"nope")), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "checksum"):
                setup_runtime.install_model("voices-v1.0.bin")
        self.assertEqual(list((self.root / "home/voice").iterdir()), [])


class FinishTests(Sandbox):
    def movie(self, name, seconds, pitch, fps=30):
        """A colour clip whose audio is deliberately a little longer than its picture."""
        import av

        path = self.root / f"{name}.mp4"
        with av.open(str(path), "w") as out:
            video, sound = out.add_stream("libx264", rate=fps), out.add_stream("aac", rate=48_000, layout="stereo")
            video.width, video.height, video.pix_fmt = 64, 48, "yuv420p"
            for _ in range(round(seconds * fps)):
                out.mux(video.encode(av.VideoFrame.from_ndarray(np.full((48, 64, 3), 90, np.uint8), format="rgb24")))
            out.mux(video.encode(None))
            t = np.arange(round((seconds + 0.1) * 48_000)) / 48_000
            tone = np.tile((0.2 * np.sin(2 * np.pi * pitch * t)).astype(np.float32), (2, 1))
            for i in range(0, tone.shape[1], 1024):
                frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(tone[:, i : i + 1024]), format="fltp", layout="stereo")
                frame.sample_rate, frame.pts = 48_000, i
                out.mux(sound.encode(frame))
            out.mux(sound.encode(None))
        return path

    def test_each_chapter_keeps_its_own_sound_in_its_own_place(self):
        movies = [self.movie("a", 1, 300), self.movie("b", 2, 600), self.movie("c", 1, 900)]
        sheets = []
        for m in movies:
            sheets.append(m.with_suffix(".json"))
            sheets[-1].write_text(json.dumps({"lines": [[0.25, 0.75, m.stem]]}))
        target = self.root / "film.mp4"
        self.assertAlmostEqual(finish.join(movies, sheets, target, -16), 4, places=2)
        audio = finish.sound(target, 4 * 48_000)[0]
        for start, pitch in ((0.3, 300), (1.3, 600), (2.6, 600), (3.3, 900)):
            part = audio[round(start * 48_000) :][:19_200]
            self.assertAlmostEqual(np.argmax(np.abs(np.fft.rfft(part))) * 2.5, pitch, delta=5)
        self.assertIn("00:00:03,250 --> 00:00:03,750\nc", target.with_suffix(".srt").read_text())
        self.assertFalse(list(self.root.glob(".*partial*")))

    def test_different_sizes_or_rates_are_refused(self):
        movies = [self.movie("a", 1, 300), self.movie("b", 1, 300, fps=15)]
        with self.assertRaisesRegex(ValueError, "Render every scene again"):
            finish.join(movies, [None, None], self.root / "film.mp4", -16)
        self.assertFalse((self.root / "film.mp4").exists())


class ColourTests(Sandbox):
    def test_a_drawn_colour_survives_the_video_file(self):
        from fractions import Fraction

        import av
        import manim_video
        from manim._config.video_encoder import VideoEncoderSpec

        path = self.root / "colour.mp4"
        spec = VideoEncoderSpec("mp4", "libx264", "yuv420p", 64, 64, Fraction(30), (("crf", "10"),))
        drawn = [(255, 239, 0), (255, 111, 83), (136, 136, 136)]
        encoder = manim_video.Encoder(target=path, spec=spec)
        for rgb in drawn:
            encoder.write_frame(np.full((64, 64, 4), (*rgb, 255), np.uint8), repeat=5)
        encoder.finish()
        finish.join([path], [None], self.root / "film.mp4", -16)
        for file in (path, self.root / "film.mp4"):
            with av.open(str(file)) as src:
                context = src.streams.video[0].codec_context
                tags = [int(x) for x in (context.colorspace, context.color_range, context.color_primaries, context.color_trc)]
                self.assertEqual(tags, [1, 1, 1, 13])
                frames = list(src.decode(video=0))
            self.assertEqual(len(frames), 15)
            for i, rgb in enumerate(drawn):
                shown = frames[5 * i + 2].reformat(format="rgb24", src_colorspace="ITU709").to_ndarray()[32, 32]
                np.testing.assert_allclose(shown, rgb, atol=4)


class PackageTests(unittest.TestCase):
    def test_versions_and_names_agree(self):
        load = lambda p: json.loads((ROOT / p).read_text())  # noqa: E731
        version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
        manifests = [load(f"plugins/manim-agent/{p}plugin.json") for p in ("", ".claude-plugin/", ".codex-plugin/")]
        manifests.append(load(".claude-plugin/marketplace.json")["plugins"][0])
        self.assertEqual({(m["name"], m["version"], m["description"]) for m in manifests}, {("manim-agent", version, manifests[0]["description"])})
        self.assertIn(f"## {version}", (ROOT / "CHANGELOG.md").read_text())

    def test_links_resolve_and_nothing_private_is_included(self):
        private = re.compile(r"/Users/\w+|/home/\w+|192\.168\.|local/share/manim-studio")
        folders = (p for p in ROOT.rglob("*") if p.is_file() and not {".git", ".venv", "__pycache__", ".ruff_cache", ".claude"} & set(p.relative_to(ROOT).parts))
        for path in folders:
            if path.suffix not in (".md", ".py", ".toml", ".json", ".yml", ".yaml", ".txt") or path == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(private.search(text), path)
            for link in re.findall(r"\]\(([^)#\s]+)", text) if path.suffix == ".md" else ():
                if "://" not in link:
                    self.assertTrue((path.parent / link).exists(), f"{path.relative_to(ROOT)}: {link}")


if __name__ == "__main__":
    unittest.main()
