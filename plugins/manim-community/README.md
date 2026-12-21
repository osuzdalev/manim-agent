# Manim Community · 0.2.3

A local plugin for turning mathematical and scientific ideas into editable films with [Manim Community Edition](https://www.manim.community/). Use **$manim** with a subject, audience and desired result. The skill puts a question and a visual experiment first, then writes, renders and checks the explanation. It includes a [3Blue1Brown viewing guide](skills/manim/references/3blue1brown.md), [transcript analysis](skills/manim/references/transcript-study.md), [SoME judging commentary](skills/manim/references/judging.md) and [18 additional film studies](skills/manim/references/some.md).

This independent local project has no affiliation with the creators or maintainers of the works it studies. Their footage, voices and scores are not distributed. The original film code produces its own sound locally. The plugin requires no service, API key, account connection or background process.

## Try it

> Use $manim to explain why an equal chance at each fork does not make every destination equally likely. Let me follow two paths. Add a soft piano chord that grows with each row, and render a 1080p video.

> Use $manim to make the reasoning in my existing scene clearer. Find the first place a learner has to guess what changed. Fix it and review the transition in the rendered file.

## Five editable films

| Project choice | Scene | What to notice |
| --- | --- | --- |
| [paths](skills/manim/assets/films/paths.py) | PathsToTheMiddle | A guess is tested against counted paths. At 51 seconds, one note enters for every reachable point. |
| [tower](skills/manim/assets/films/tower.py) | StraightLines | An overhead view turns a spatial puzzle into a right triangle. |
| [mirror](skills/manim/assets/films/mirror.py) | EllipticMirror | Two lengths unfold onto a ruler. A wave of 180 reflected rays makes the invariant visible. |
| [sunflower](skills/manim/assets/films/sunflower.py) | SunflowerTurns | A direction nearly repeats after 21 steps. A second count reveals the opposite spiral. |
| [beats](skills/manim/assets/films/beats.py) | HearingBeats | The actual tones and the moving arrows share a mathematical clock. There is no backing track. |

The five films work with their own instrumental cues or a timed local recording. For the deep British bass narrator, run `uv run python tools/narrate.py PathsToTheMiddle.json` before rendering. The voice is synthesized locally, with no samples from reference films. Add `--voice af_heart` to choose the previous narrator. The separate [offline voice runtime](skills/manim/references/sound.md) is set up on this Mac. The reader writes a WAV and line timings and protects existing takes. Read [writing and timing](skills/manim/references/narration.md) and [sound design](skills/manim/references/sound.md). Music stays very quiet, with no percussion or recurring accompaniment. A change in the sound should explain a change in the picture.

## Optional voice effects

For new lines, use `python3 tools/monster.py --text "Put it down." --preset daemon --out character.wav` in a project created by this release. For recorded speech, replace the text option with the dry WAV path. The [voice effects guide](skills/manim/references/monster.md) covers the metallic voice, gradual transformation, stereo masters and timed tracks. These effects are opt-in. The default narrator stays the same.

## Project commands

From this package root, choose a **new writable location outside the package**. Python 3.11 or later, uv and the platform’s Cairo build dependencies are needed for this workflow. The starter pins Manim CE 0.22.1. The five films use LaTeX and dvisvgm. Use `--example starter` and `scenes.py SecantToTangent` for a no-LaTeX preview.

```sh
python3 skills/manim/scripts/studio.py new ~/my-manim-film --example paths
cd ~/my-manim-film
uv sync
uv run python tools/doctor.py
uv run python tools/studio.py render paths.py PathsToTheMiddle
uv run python tools/studio.py render paths.py PathsToTheMiddle --final
```

The creator copies code and configuration. It does not install dependencies. Review Python files before running them. Each render gets its own folder with the video, source hashes, command line, log, inspection JSON, contact sheet and any subtitles. Use `--example all` for all films and the starter. The optional Typst starter needs `uv sync --extra typst`. See [environment](skills/manim/references/environment.md) and [render and review](skills/manim/references/render-and-review.md).

## Local installation

If the local marketplace is already registered, refresh from the client you use.

```sh
codex plugin add manim-community@manim-local
claude plugin update manim-community@manim-local --scope user
```

For a new installation, register the directory containing the marketplace manifests first, then use `codex plugin add manim-community@manim-local` or `claude plugin install manim-community@manim-local --scope user`. Start a new session to reload skill discovery. The native CE workflow was tested with Cairo on Apple silicon. Other platforms and renderers need independent verification.

See [sources](skills/manim/references/sources.md), [license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
