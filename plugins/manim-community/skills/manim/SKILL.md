---
name: manim
description: Create, edit, render, and visually review mathematical animations with Manim Community Edition. Use for Manim scenes, mathematical explainer videos, animated derivations, graphs, geometry, and 3D visualizations. For existing and new Manim CE projects, using the `manim` Python package and CLI; very large scenes render on ManimGX, a faster engine with the CE API.
---

# Manim Community

Turn a mathematical idea into a clear animation and editable, reproducible Python source. Target Manim CE's public API. This package was verified against **0.22.0** and its examples were rendered on **0.22.1**; check the installed version before using version-sensitive features.

## Establish the project

- Inspect the scene imports, `pyproject.toml`, lockfile, `manim.cfg`, and existing visual conventions. Use the `manim` package and `from manim import ...`. This plugin targets the CE API; if imports use `manimlib`, identify that as a different library and do not mix its APIs into CE code.
- **Very large scenes use ManimGX.** Switch when render time is the bottleneck: thousands of mobjects or subpaths, large geometry rebuilt every frame, high-resolution surfaces, simulations, or long 1080p60 renders. ManimGX is a Rust/GPU engine with the CE API. Keep small scenes on CE. If the project already imports `manimgx`, follow [manimgx.md](references/manimgx.md) for its CLI and differences.
- Use the project's interpreter (`uv run python -m manim` or its virtual environment), not whichever `manim` happens to be on PATH. Run `--version` and consult that version's CLI help.
- For installation, upgrades, or broken native dependencies, read [environment.md](references/environment.md). Respect existing pins unless an upgrade is requested. For a new project, start from [assets/starter](assets/starter), which pins the verified release. Recheck official releases when asked for latest.
- A scene is executable Python. Inspect unfamiliar scene code and imports before running it, just as with another program.

## Community visual style

Always use the Manim Community palette: `BLACK` background, `WHITE` neutral geometry, axes, outlines, labels, and prose. Use built-in `BLUE`, `RED`, `GREEN`, `YELLOW`, and their standard variants for meaningful distinctions and emphasis. Keep a quantity's color consistent across its geometry and equations. Do not introduce custom hex palettes, tinted backgrounds, off-white text, or decorative brand themes. Set `background_color = #000000` in the project config so inherited user settings do not change the intended background. The project's official logo colors are logo artwork, not an animation palette.

## Explain through motion

For a small animation, give a short plan and implement it. For a longer explainer, first define the audience, mathematical claim, and a few visual beats with estimated timings. Ask only for choices that substantially change the result. Do not require an approval round or a planning document for every scene.

Use [storytelling.md](references/storytelling.md) when developing an explanation. Verify the mathematics, units, domain, and limiting cases separately from whether the picture looks plausible. Keep meaningful objects and color roles consistent between beats. Animate the relationship being explained, not just the arrival of text.

## Implement

Read only the relevant reference:

| Work | Reference |
| --- | --- |
| Scene lifecycle, transforms, updaters, renderer debugging | [core.md](references/core.md) |
| Equations, LaTeX, Typst, fonts, mathematical graphing | [math-and-text.md](references/math-and-text.md) |
| Moving cameras, 3D, performance, narration, sections | [advanced.md](references/advanced.md) |
| Larger CE simulations and attention diagrams | [complex-examples.md](references/complex-examples.md) |
| CLI, formats, transparency, caching, visual review | [render-and-review.md](references/render-and-review.md) |
| Parameter-driven motion, rolling/loci, sweeps, limits, loop zooms, verified pitfalls | [techniques.md](references/techniques.md) |
| Shot language, camera moves, easing, holds, 3D comfort | [cinematography.md](references/cinematography.md) |
| Old ManimGL or pre-0.15 code found online | [porting.md](references/porting.md) |
| Multi-scene videos: model/view split, semantic colour, timelines, iteration | [production.md](references/production.md) |
| Reference-quality films (quadratic formula, Fourier π, linear and complex maps, derivative, Lorenz, 3D): house style and techniques | [gallery.md](references/gallery.md) |
| Very large scenes on ManimGX: when to switch, engine-neutral files, tested differences | [manimgx.md](references/manimgx.md) |
| Version changes and authoritative entry points | [sources.md](references/sources.md) |

Prefer `Scene`, `MovingCameraScene`, or `ThreeDScene` with ordinary `construct()` implementations. Keep rendering settings outside scene logic where practical. Derive geometry from data and coordinate transforms rather than pixels. Use semantic equation parts and parameter-driven geometry; avoid brittle glyph indices or expensive per-frame typesetting.

The starter contains independently renderable examples: `SecantToTangent`, `EquationTransform`, `SurfaceDemo`, `CameraDemo`, and an optional `TypstFormula`. Adapt only what the task needs; do not put every example in a new deliverable. [assets/examples](assets/examples) holds tested reference scenes for the techniques and camera references: `LineIntegralCurtain`, `RollingCycloid`, `TimesTableSweep`, `SierpinskiLoopZoom`, `PushInReveal`, `EasedOrbit`. `large_scenes.py` (`BigSurface`, `ManyDots`, `DenseChords`) shows the engine-neutral CE/ManimGX file used for the large-scene benchmarks. [assets/examples/gallery](assets/examples/gallery) holds nine MIT-licensed films from the ManimGX README. They are the best-crafted Manim-API code available, and six of them render on CE. Read them for patterns; copy only what fits.

## Render, inspect, improve

1. Render the exact scene at low quality with Cairo unless the project requires OpenGL. Specify the scene class; do not render every class by accident.
2. Confirm the actual artifact path from output and filesystem. A successful process alone does not establish a correct animation.
3. Run `scripts/inspect_video.py` with the same Python environment to decode the video and produce timestamped frames, a contact sheet, and JSON metadata. Read the help first. Inspect the images with an available image-viewing tool. Sample the key mathematical and transition moments explicitly when uniform samples miss them.
4. Fix clipping, overlaps, missing glyphs, broken correspondence, misleading scales, frozen updaters, and unreadable pacing. Use playback when available to judge motion and audio. Still frames do not verify timing or sound; state that limitation if playback is unavailable.
5. Render the requested final quality and inspect it again. Default to a readable 1080p/30fps MP4 for delivery if the user has not specified another target; preview with `-ql`. Do not automatically choose 4K/60fps.

Deliver the playable video or local file link, source, exact render command, and dependency/version information. Keep the final answer focused on the animation and any material unresolved issue. If rendering is blocked, provide the source and precise blocker; never call unrendered code a finished video.
