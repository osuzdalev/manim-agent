---
name: manim
description: Create, improve, render and review mathematical or scientific explainer videos with Manim Community Edition. Use for 3Blue1Brown-inspired visual explanations, Summer of Math Exposition (SoME) storytelling, turning an article into a film or explaining a topic from many sources, geometry, derivations, graphs, algorithms, probability, simulations, 3D, narration timing, monster voice effects and sound that follows the mathematics. Includes editable CE projects, original short films, and video and audio diagnostics.
---

# Manim Agent

Turn a question into a narrated film that a person can understand, watch and edit. **Use Manim Community Edition.** The verified baseline is CE 0.22.1, Python 3.12 and Cairo. Work in the user’s language. For a small edit, make the relevant checks without forcing a full production.

## Before the first film

Run `~/.manim-agent/bin/manim-agent doctor`. If the command is missing, or older than this plugin, run `uv run --no-project --python 3.12 <this skill>/scripts/agent.py setup --dry-run`, show the user the plan, and repeat it with `--yes` once they agree. It installs Manim, a local narrator (about 600 MB, `--no-voice` skips it) and the command into `~/.manim-agent`. LaTeX is the user’s own install and only `MathTex` and `Tex` need it. `MathTypst` formulas work without it. Details are in [environment](references/environment.md).

Then run `manim-agent config`. **Those settings are the user’s taste. Follow them**: language, tone, teaching style, fonts, background, voice, music, resolution and output folder. A request in the conversation wins over a setting. To change one film, write the setting in its `film.toml`. Change the user’s `config.toml` only when they ask for a new default.

## Choose the mode first

- **Faithful.** The user gives one structured piece and wants it as a film: "animate this article", "turn this into a video". Keep its points, their order, its punchlines and its own figures. Retell it for the ear and the eye. Never read it aloud, and add no data or conclusions of your own.
- **Melting pot.** The user gives several sources, or a question or topic. You find the one question, order the claims by what depends on what, and teach it.

Say which mode you chose. Pass it to `new`, which records it in `film.toml`, and follow [the guide to the two modes](references/modes.md). `manim-agent check` shows which points of a faithful film are told, and traces a melting pot’s claims to their sources.

```sh
manim-agent new playbook --mode faithful --source https://example.org/article      # --section "Heading" for one part
manim-agent new tides --mode melting-pot --source URL --source notes.md            # or no source, for a topic
```

## Four layers, in this order

A film is built in layers. Each one uses only the layers before it, and hands the next one something exact to work with: **results and intentions, never a method to decode**. Finish a layer before starting the next. `manim-agent status PROJECT` shows where a film stands and what comes next.

| Layer | You decide | You hand over |
| --- | --- | --- |
| **1. Words** `script.toml` | The argument and every spoken line, by the mode | Lines with a key and, where it helps, a `sense` |
| **2. Voice** `manim-agent voice` | The rhythm: where to pause and how long | The recording, the time of every word and of every pause |
| **3. Picture** `film.py`, `manim-agent render` | What to show, when, and how fast | The film, and a log of all that happens on screen |
| **4. Sound** `sound.toml`, `manim-agent sound` | Which moments get music, how it feels, which way it goes | The finished mix |

```sh
manim-agent new why-squares --mode melting-pot --title "Why odd numbers make squares"   # a complete small film to replace
manim-agent look playbook            # faithful: the source's images and animations, to open
manim-agent check why-squares        # 1. points told and in what order, or untraced claims
manim-agent voice why-squares        # 2. reads it, and prints when each line starts and how much is silence
manim-agent render why-squares       # 3. 480p drafts of every scene, with the voice. Add a scene name for just one
manim-agent sound why-squares        # 4. takes seconds and never renders the picture again. --list shows every event
manim-agent render why-squares --final && manim-agent finish why-squares   # one MP4 and SRT, drafts deleted
```

1. **Words.** Write the whole narration first, from beginning to end. `script.toml` holds one chapter per scene and one line per thought. For a faithful film, fill in `outline.toml` before it. A line may carry a `sense`: a few free words on what it is doing, such as "a counter-argument", "the example that breaks the rule" or "a small joke". Any words will do, and most lines need none. The later layers read them.
2. **Voice.** The narration is read at its own speed, and about 22% of the film is pause, as in 3Blue1Brown’s lessons. Pauses have names (`run`, `breath`, `name`, `turn`, `think`). Put one where the viewer needs to look or think. Everything after this is timed to the recording, so settle the words and the rhythm now.
3. **Picture.** Read each line’s words, `sense` and times, then decide what the viewer has to see. In `film.py`, subclass `Chapter`. Start an event on the word that names it, `self.go(self.on("shrink", "collapses"), 1.6, ...)`, or part of the way through a line, `self.at("shrink", 0.4)`. Let big movements use the silence after a line, `self.breath("shrink")`. The length of the phrase tells you how fast to move. Give the events that carry the story a few words, `shows="building time collapses"`: the log measures what moved, and only you know what it stands for. `render` prints a contact sheet for each scene. Open every one, and fix overlaps, text that leaves its box, empty stretches and `LATE` messages.
4. **Sound.** Only when the picture is right. Read the list that `manim-agent sound` prints: every event with its time, size and direction, what it shows, and the words around it. Do not open `film.py` for this. Then write `sound.toml`, as described in [sound design](references/sound.md).

If you change a layer, the ones after it are out of date, and the tool says so. `self.play` overrides the `run_time` of the animations inside it, so put a quick fade and a slow move in separate `go` calls. Watch or sample the finished file, then give the user its path.

Keep files where the tool puts them. Never save drafts, frames or zip files to the Desktop, the user’s project or the output folder. Drafts live in the project’s `.work`, and each render replaces the last. `manim-agent clean` clears what unfinished films left behind.

In someone’s existing Manim project, keep its interpreter, layout and pins, and use the native commands in [render and review](references/render-and-review.md). Inspect unfamiliar Python before running it. The original author’s `manimlib` is a different library. See [porting](references/porting.md).

## Teach through the picture

In a faithful film the author has already chosen the question, the examples and the order. Use this section for how to show and say them.

Use 3Blue1Brown as the primary teaching and visual reference. Start with [how to build an explanation](references/storytelling.md) for a new explainer. For the specific reasons behind the SoME selections, see [Sanderson’s judging commentary](references/judging.md). For individual techniques, consult the [3Blue1Brown viewing guide](references/3blue1brown.md) first, then [18 selections from six SoME editions](references/some.md). Study methods and create original scripts, imagery and sound.

1. State who is watching, what they already know and the question they will be able to answer. Start with an actual situation, surprising visual, useful task or guess they can test. Make it clear early why the answer matters.
2. Name the object to follow, what changes and what stays fixed. Show one instance at a readable scale. Let a difficulty in that example motivate the next move. Vary one thing, include a telling edge case or objection where useful, then generalize.
3. Preserve the same object through a change in representation. Put measurements directly on the diagram. Carry a shape, color or label into the corresponding equation. Let the viewer see the relationship before a caption resolves it. Use camera moves only to expose a needed comparison.
4. Give the important inference time. Close by returning to the opening question with the evidence still visible. Distinguish demonstrations, approximations and proofs. Check the mathematics independently from whether the scene looks plausible.

For a longer lesson, sketch a short timed sequence. For each shot, identify the viewer’s task, the visible reference, the spoken thought and any sound cue. Proceed with implementation unless a material choice requires clarification.

## Voice and sound

- Use [narration and timing](references/narration.md) for script work. Point to a specific object, invite a prediction, voice the plausible objection and reason through it. Vary sentence length. Hold the picture steady while a thought develops. The [measured rules](references/transcript-study.md) say when to pause, when to name a term and how often to ask.
- The configured voice is the default. `bass` is a deep, close British narrator. Check every numeral, acronym and file name, and use `say` in `script.toml` for the ones it misreads. A user’s own recording goes in `voice/<Scene>.wav` and always wins. Never use a paid voice service or record a microphone without being asked.
- Follow [sound design](references/sound.md). A soft jazz piano says what the scene says: it goes down when something collapses, climbs when something speeds up, goes round with a loop, turns tense at an obstacle and bright at the way out. You decide this last, in `sound.toml`, with a reason for each moment. **No percussion, background beat or loop** unless the user’s settings or request say otherwise. 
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
| The jazz accompaniment | [jazz_piano.py](scripts/jazz_piano.py) |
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
2. Recheck the facts and the arithmetic apart from the picture. Run `manim-agent check`, then compare the contact sheets with the source yourself, and credit it on screen.
3. Check the sound around the first word, the quiet gaps and the ending. Say plainly what you could not check, such as how the voice sounds.
4. Deliver the film’s path, what it covers, what you left out, and any number you made up to illustrate a point.
