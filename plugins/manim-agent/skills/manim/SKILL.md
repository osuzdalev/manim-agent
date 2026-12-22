---
name: manim
description: Create, improve, render and review mathematical or scientific explainer videos with Manim Community Edition. Use for 3Blue1Brown-inspired visual explanations, Summer of Math Exposition (SoME) storytelling, geometry, derivations, graphs, algorithms, probability, simulations, 3D, narration timing, monster voice effects and sound that follows the mathematics. Includes editable CE projects, original short films, and video and audio diagnostics.
---

# Manim Agent

Turn a question into a narrated film that a person can understand, watch and edit. **Use Manim Community Edition.** The verified baseline is CE 0.22.1, Python 3.12 and Cairo. Work in the user’s language. For a small edit, make the relevant checks without forcing a full production.

## Before the first film

Run `~/.manim-agent/bin/manim-agent doctor`. If the command is missing, or older than this plugin, run `uv run --no-project --python 3.12 <this skill>/scripts/agent.py setup --dry-run`, show the user the plan, and repeat it with `--yes` once they agree. It installs Manim, a local narrator (about 600 MB, `--no-voice` skips it) and the command into `~/.manim-agent`. LaTeX is the user’s own install and only formulas need it. Details are in [environment](references/environment.md).

Then run `manim-agent config`. **Those settings are the user’s taste. Follow them**: language, tone, teaching style, fonts, background, voice, music, resolution and output folder. A request in the conversation wins over a setting. To change one film, write the setting in its `film.toml`. Change the user’s `config.toml` only when they ask for a new default.

## The path from idea to film

```sh
manim-agent new why-squares --title "Why odd numbers make squares"   # prints the project folder
manim-agent voice why-squares              # reads script.toml, measures it, prints when each line starts
manim-agent render why-squares             # 480p drafts of every scene, side by side
manim-agent render why-squares TheCorner   # only one scene
manim-agent render why-squares --final     # full quality
manim-agent finish why-squares             # one MP4 and SRT in the output folder, drafts deleted
```

1. **Write the script first.** `script.toml` holds one chapter per scene and one line per thought. Give each line a key and leave a longer pause after a question. The voice is measured, so nothing has to be guessed or stretched.
2. **Time the picture to the words.** In `film.py`, subclass `Chapter` and place each animation with `self.go(self.at("key", 0.4), 0.8, ...)`: 40% of the way through that line, for 0.8 seconds. Rewording a line moves its animations with it. `self.play` overrides the `run_time` of the animations inside it, so put a quick fade and a slow move in separate `go` calls.
3. **Look at your drafts.** `render` prints a contact sheet for each scene. Open every one. Fix overlaps, text that leaves its box, empty stretches and `LATE` messages, then render those scenes again.
4. **Finish.** `finish` refuses a scene that changed after its final render. Watch or sample the finished file, then give the user its path.

Keep files where the tool puts them. Never save drafts, frames or zip files to the Desktop, the user’s project or the output folder. Drafts live in the project’s `.work`, and each render replaces the last. `manim-agent clean` clears what unfinished films left behind.

In someone’s existing Manim project, keep its interpreter, layout and pins, and use the native commands in [render and review](references/render-and-review.md). Inspect unfamiliar Python before running it. The original author’s `manimlib` is a different library. See [porting](references/porting.md).

## Teach through the picture

Use 3Blue1Brown as the primary teaching and visual reference. Start with [how to build an explanation](references/storytelling.md) for a new explainer. For the specific reasons behind the SoME selections, see [Sanderson’s judging commentary](references/judging.md). For individual techniques, consult the [3Blue1Brown viewing guide](references/3blue1brown.md) first, then [18 selections from six SoME editions](references/some.md). Study methods and create original scripts, imagery and sound.

1. State who is watching, what they already know and the question they will be able to answer. Start with an actual situation, surprising visual, useful task or guess they can test. Make it clear early why the answer matters.
2. Name the object to follow, what changes and what stays fixed. Show one instance at a readable scale. Let a difficulty in that example motivate the next move. Vary one thing, include a telling edge case or objection where useful, then generalize.
3. Preserve the same object through a change in representation. Put measurements directly on the diagram. Carry a shape, color or label into the corresponding equation. Let the viewer see the relationship before a caption resolves it. Use camera moves only to expose a needed comparison.
4. Give the important inference time. Close by returning to the opening question with the evidence still visible. Distinguish demonstrations, approximations and proofs. Check the mathematics independently from whether the scene looks plausible.

For a longer lesson, sketch a short timed sequence. For each shot, identify the viewer’s task, the visible reference, the spoken thought and any sound cue. Proceed with implementation unless a material choice requires clarification.

## Voice and sound

- Use [narration and timing](references/narration.md) for script work. Point to a specific object, invite a prediction, voice the plausible objection and reason through it. Vary sentence length. Hold the picture steady while a thought develops. Leave longer pauses for an actual comparison, calculation or prediction.
- The configured voice is the default. `bass` is a deep, close British narrator. Check every numeral, acronym and file name, and use `say` in `script.toml` for the ones it misreads. A user’s own recording goes in `voice/<Scene>.wav` and always wins. Never use a paid voice service or record a microphone without being asked.
- Follow [sound design](references/sound.md). Favor silence and soft chords tied to an event in the picture. **No percussion, background beat, loop or driving accompaniment** unless the user’s settings or request say otherwise. If a collection grows, let a chord gain one note at each addition.
- For a monster voice or an effect on a voice, use [the voice effects guide](references/monster.md). Process the voice alone.

## Picture

Take colors from `film_tools`: `FOCUS` yellow, `MAIN` blue, `GOOD` green, `BAD` red on black. They are measured from 3Blue1Brown’s videos and follow the settings. **Avoid CE’s `YELLOW` and every pastel `_A` or `_B` shade**. They look faded on black. Fill solidly, at `AREA` for a region and `TINT` behind words. Keep guides dim and each color’s meaning stable. Reinforce color with shape, a symbol or a position. See [color](references/colour.md). Take fonts from `film_tools` (`SERIF`, `SANS`, `MONO`), and use `words` and `seat` for text that stays evenly spaced and on one baseline. Give the diagram most of the frame. Say on screen when a number is illustrative or data is synthetic.

## Implement with the closest example

| Task | Start here |
| --- | --- |
| Discrete choices, path counting, grouped sound cues | [paths.py](assets/films/paths.py) |
| Reflection, a conserved length, a wave of rays | [mirror.py](assets/films/mirror.py) |
| Pattern formation, a scale change and two counting rules | [sunflower.py](assets/films/sunflower.py) |
| A signal, rotating vectors and timed audio | [beats.py](assets/films/beats.py) |
| 3D construction, plan view and a proof | [tower.py](assets/films/tower.py) |
| Shared timing, vector batches, piano cues and optional voice | [film_tools.py](assets/films/film_tools.py) |
| Graph, equation transform, surface, camera or Typst starter | [starter](assets/starter) |
| Core lifecycle, transforms, updaters and debugging | [core](references/core.md) |
| Equations, LaTeX, Typst, fonts and mathematical graphing | [math and text](references/math-and-text.md) |
| Camera moves, easing and 3D composition | [cinematography](references/cinematography.md) and [advanced CE](references/advanced.md) |
| Rolling, loci, sweeps, limits and loop zooms | [techniques](references/techniques.md) |
| Lorenz, attention and multi-scene projects | [complex examples](references/complex-examples.md) and [production](references/production.md) |
| Supplemental third-party scenes, six CE-compatible | [gallery](references/gallery.md) |
| Existing or explicitly requested ManimGX workflows only | [optional engine](references/manimgx.md) |
| Upstream behavior and maintenance | [sources](references/sources.md) |

Use ordinary `Scene`, `MovingCameraScene` or `ThreeDScene` classes. Separate the numerical model, the visible objects and their timing. Bind linked views to the same parameter. Use data coordinates, meaningful equation parts and precomputed geometry. Avoid per-frame typesetting. Test limits, units, invariants, domains and representative intermediate states.

## Check before you deliver

1. Inspect real frames at the opening, each transition, the key inference and the end, at full size and small.
2. Recheck the facts and the arithmetic apart from the picture. Compare the film with its source when it explains someone’s article or paper, and credit it on screen.
3. Check the sound around the first word, the quiet gaps and the ending. Say plainly what you could not check, such as how the voice sounds.
4. Deliver the film’s path, what it covers, what you left out, and any number you made up to illustrate a point.
