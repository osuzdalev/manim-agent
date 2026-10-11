# Manim Community for Codex

A skills-based plugin for creating mathematical explanations with Manim Community Edition. It combines concise authoring guidance, version-aware setup and migration notes, runnable examples, and inspection of the actual rendered video.

This is a local candidate integration, structured for possible upstream adoption. It has not been published or endorsed by the Manim Community project. The official Manim logos remain attributed to their upstream authors.

## Use

Invoke **Manim Community** or `$manim` and describe the mathematical idea and intended audience. For example:

- “Explain why the derivative of x² is 2x with an animated secant approaching a tangent.”
- “Animate this derivation, keep corresponding symbols aligned, and render an MP4.”
- “Inspect my Manim scene for incorrect updater behavior and clipped labels.”
- “Upgrade this CE project to the latest stable release and verify its renders.”

The skill can also be selected automatically for relevant Manim work. It uses Codex's existing file, shell, and image-viewing tools. It does not need an MCP server, account connection, or background service. Installing the plugin itself does not install Python or Manim.

## Visual style

Black background, white neutral geometry and text, and Manim’s built-in blue, red, green, yellow, and related constants for mathematical emphasis. The skill and starter share this rule.

## Runtime

The bundled starter is pinned to Manim **0.22.0**, tested on Python **3.12** with Cairo. Upstream supports Python >=3.11. Copy the starter to a writable project and run `uv sync`; use `uv sync --extra typst` for the optional Typst scene. Render with the project's interpreter:

```sh
uv run python -m manim -ql scenes.py SecantToTangent
```

The graph example uses Pango text and does not require LaTeX. `EquationTransform` requires LaTeX and dvisvgm. `TypstFormula` uses the optional Typst Python package. Additional OS build dependencies depend on the platform; see the skill's environment reference.

Examples cover parameter-driven graphing, semantic equation transforms, a 3D surface, a moving camera, and Typst mathematics. The video inspector creates full-size samples, a contact sheet, and metadata using PyAV/Pillow. Contact sheets support visual review; they do not replace playback for motion or audio checks.

## Scope

This plugin exclusively supports Manim Community Edition: the `manim` package, its public APIs, and its Cairo/OpenGL renderers. Narration and presentation integrations are optional workflows whose dependencies must be checked separately. This version's test evidence covers macOS ARM64 and Cairo, not every supported platform or OpenGL.

Sources and maintenance guidance are in `skills/manim/references/sources.md`. Logo provenance and license notices are in `THIRD_PARTY_NOTICES.md` and `assets/licenses/`.
