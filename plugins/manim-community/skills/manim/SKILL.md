---
name: manim
description: Create, improve, render and review mathematical or scientific explainer videos with Manim Community Edition. Use for 3Blue1Brown-inspired visual explanations, Summer of Math Exposition (SoME) storytelling, geometry, derivations, graphs, algorithms, probability, simulations, 3D, narration timing, monster voice effects and sound that follows the mathematics. Includes editable CE projects, original short films, and video and audio diagnostics.
---

# Manim Community

Deliver an understandable argument, a playable film and editable source. **Use Manim Community Edition by default, including for large scenes.** The verified baseline is CE 0.22.1, Python 3.12 and Cairo. Work in the user’s language. For a small edit, make the relevant checks without forcing a full production workflow.

## Teach through the picture

Use 3Blue1Brown as the primary teaching and visual reference. Start with [how to build an explanation](references/storytelling.md) for a new explainer. For the specific reasons behind the SoME selections, see [Sanderson’s judging commentary](references/judging.md). For individual techniques, consult the [3Blue1Brown viewing guide](references/3blue1brown.md) first, then [18 selections from six SoME editions](references/some.md). Study methods and create original scripts, imagery and sound.

1. State who is watching, what they already know and the question they will be able to answer. Start with an actual situation, surprising visual, useful task or guess they can test. Make it clear early why the answer matters.
2. Name the object to follow, what changes and what stays fixed. Show one instance at a readable scale. Let a difficulty in that example motivate the next move. Vary one thing, include a telling edge case or objection where useful, then generalize.
3. Preserve the same object through a change in representation. Put measurements directly on the diagram. Carry a shape, color or label into the corresponding equation. Let the viewer see the relationship before a caption resolves it. Use camera moves only to expose a needed comparison.
4. Give the important inference time. Close by returning to the opening question with the evidence still visible. Distinguish demonstrations, approximations and proofs. Check the mathematics independently from whether the scene looks plausible.

For a longer lesson, sketch a short timed sequence. For each shot, identify the viewer’s task, the visible reference, the spoken thought and any sound cue. Proceed with implementation unless a material choice requires clarification.

## Voice and sound

- Use [narration and timing](references/narration.md) for script work. Point to a specific object, invite a prediction, voice the plausible objection and reason through it. Vary sentence length. Hold the picture steady while a thought develops. Leave longer pauses for an actual comparison, calculation, prediction or listening task. [Transcript evidence](references/transcript-study.md) informs these choices. Fit the edit to the recording. Never impose a fixed speech rate on a new speaker or silent text.
- Follow [sound design](references/sound.md). Favor silence and soft effects tied to mathematical events. A quiet opening is fine. **No percussion, background beat, rhythmic loop or driving accompaniment.** Under technical reasoning, lower music or take it out. If a sequence grows, consider a gentle electric-piano chord that gains one note at each meaningful addition without getting louder. Make space in the narration so the change can be heard. The primary effects reference is [Secrets of the Fibonacci Tiles at 2:21](https://www.youtube.com/watch?v=Ct7oltmdJrM&t=141s). The original CE demonstration is [PathsToTheMiddle](assets/films/paths.py).
- Respect explicit requests for silence, a different style or a particular recording. The examples generate original sound locally and accept a timed WAV. For narrated English explainers, use the **deep British bass** preset by default. Keep the delivery close, measured and intimate, with clear consonants, natural inflection and deliberate pauses before discoveries. In the generated project run `uv run python tools/narrate.py <SceneClass>.json` before rendering. Listen for every numeral and technical term, then retime lines if needed. Process the voice alone so the pitch of music and scientific demonstrations stays correct. The earlier guide voice is available with `--voice af_heart`. This Mac has a separate local runtime. The [optional reader](scripts/narrate.py) never replaces a prior take. No service is required. Do not silently use a paid voice service or record a microphone. Give audible phenomena a clean listening window.

- When a user requests a monster voice or an effect on an existing voice, use [the voice effects guide](references/monster.md). Keep the normal narrator as the default. Process the voice in isolation, check pronunciation and leave room for the delayed tail. For an audio-only request, deliver a playable take directly. A video is optional.

## Establish the project

- Inspect imports, config, lockfile, dependencies and local conventions. Use the project’s interpreter, e.g. `uv run python -m manim --version`. Inspect unfamiliar Python before executing it. Use `manim` and CE public APIs. The original author’s `manimlib` is a different library. See [porting](references/porting.md).
- For a new project, use [scripts/studio.py](scripts/studio.py) from this skill with Python 3.11+. Run `python3 /absolute/path/to/skill/scripts/studio.py new my-film --example paths` in a writable parent, then work inside `my-film`. Choose `starter` for small examples, `paths`, `mirror`, `sunflower`, `beats`, `tower` for a single film or `all` for the whole set. Copy only what helps. Never write into the plugin cache.
- Run `uv sync` and `uv run python tools/doctor.py`. Use `uv sync --extra typst` for the optional Typst starter. For installation, upgrades or native problems, read [environment](references/environment.md). Preserve unrelated pins. Verify current upstream releases when asked to upgrade.
- Use black, white, and built-in CE color families by default. Keep guides dim, the current object bright, and each color’s meaning stable across equations and geometry. Reinforce color with shape, line style, a symbol or a position. Prefer restrained serif questions, clean labels and properly typeset math. Give the diagram most of the frame. Avoid permanent headers, panels and decorative movement when they compete with the explanation.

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

## Render, review, refine

1. Render the exact selected class. In the generated example, run `uv run python tools/studio.py render paths.py PathsToTheMiddle`. This creates a fresh preview, contact sheet, review JSON and command record. In existing projects use the native CE commands in [render and review](references/render-and-review.md).
2. Inspect the actual frames with an image viewer. Check the opening, transitions, key inference, extreme values and conclusion. Review at both full size and small playback size. Use [inspect_video.py](scripts/inspect_video.py) with `--times` for moments a sample misses. Review flags in context. A deliberate hold can be exactly right.
3. Listen to the rendered audio around speech, quiet gaps, significant events and the ending. Check motion and synchronization with playback when available. Run a muted check for visual continuity. Be clear about the limits of sampling. Fix failures and rerender.
4. Add `--final` for a 1920 × 1080, 30 fps H.264 MP4 unless the user specifies another format. Inspect the final export again. Deliver the playable artifact, editable source, environment and reproduction instructions. State material assumptions, unverified aspects and any unresolved issues.
