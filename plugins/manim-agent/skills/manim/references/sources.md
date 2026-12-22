# Sources and maintenance

Release and documentation check on 22 December 2026. The baseline for the development environment, new projects and CE-compatible examples is **0.22.1**. See [PyPI](https://pypi.org/project/manim/0.22.1/), [GitHub releases](https://github.com/ManimCommunity/manim/releases/latest) and the [patch notes](https://docs.manim.community/en/stable/changelog/0.22.1-changelog.html).

For teaching and design, see [3Blue1Brown](3blue1brown.md), the [transcript study](transcript-study.md), [judging commentary](judging.md), [SoME](some.md) and [listening references](sound.md). Models used in the original films include [focal reflection](https://mathworld.wolfram.com/ReflectionProperty.html), [phyllotaxis](https://mathworld.wolfram.com/Phyllotaxis.html), [beats](https://openstax.org/books/university-physics-volume-1/pages/17-6-beats) and [ruled surfaces](https://mathworld.wolfram.com/RuledSurface.html).

Use these entry points, then inspect the installed version's public API or source for uncertain behavior. Do not treat this snapshot as a perpetual latest-version claim.

- [Project website and examples](https://www.manim.community/)
- [Official documentation](https://docs.manim.community/en/stable/)
- [Installing with uv](https://docs.manim.community/en/stable/installation/uv.html)
- [Changelog](https://docs.manim.community/en/stable/changelog.html)
- [0.22.0 changes](https://docs.manim.community/en/stable/changelog/0.22.0-changelog.html)
- [Scene, mobject, and animation concepts](https://docs.manim.community/en/stable/tutorials/building_blocks.html)
- [Rendering internals](https://docs.manim.community/en/stable/guides/deep_dive.html)
- [Configuration](https://docs.manim.community/en/stable/guides/configuration.html)
- [Text, TeX, and Typst](https://docs.manim.community/en/stable/guides/using_text.html)
- [Example gallery](https://docs.manim.community/en/stable/examples.html)
- [Tagged implementation](https://github.com/ManimCommunity/manim/tree/v0.22.1/manim)

The earlier [Manim CE skill](https://github.com/adithya-s-k/manim_skill/tree/main/skills/manimce-best-practices) was reviewed for its CE examples, topic routing, and composition workflow. This package's instructions and examples were authored for the current CE release, rather than copying its rule collection. Its blanket Python 3.7+/external FFmpeg prerequisites and older CLI assumptions are not the baseline here.

Maintenance: check release notes; update the pins in `requirements/`; inspect changes to public APIs, CLI/config, text engines, and renderer behavior; lock dependencies; render all examples supported by the selected engine; review frames; run helper/package tests; record platform and test limits. An upstream adoption should additionally exercise supported OSes and requested renderers in CI.

## Complex CE examples

The earlier repository was inspected at `cef045011722d285692e3381d12d4d637da56e18`, especially the CE files `lorenz_attractor.py`, `attention/helpers.py`, and `attention/scenes.py`. Numerical spot checks confirmed the attention-normalization issue discussed in [complex-examples.md](complex-examples.md). This was a source review with targeted numerical checks, not a rendering certification of that collection. Follow only its `skills/manimce-best-practices/` subtree for implementation references.

## Archive and community references (2026-11-02)

- [The Manim Repository](https://themanimrepository.wordpress.com) (2022): about 30 posts, mostly ManimGL or CE 0.7–0.16. They were mined for techniques only, and [techniques.md](techniques.md) reimplements them for CE 0.22. Tom Edgar's linked [MVPS](https://github.com/Tom-Edgar/MVPS) scripts are ManimGL under AGPL-3.0, and the Lissajous author restricts reuse, so no code was copied.
- Official docs studied for the fundamentals in [core.md](core.md), [math-and-text.md](math-and-text.md), and [advanced.md](advanced.md): the [building blocks tutorial](https://docs.manim.community/en/stable/tutorials/building_blocks.html), the [reference index](https://docs.manim.community/en/stable/reference.html), the [example gallery](https://docs.manim.community/en/stable/examples.html), and the [moving camera module](https://docs.manim.community/en/stable/reference/manim.scene.moving_camera_scene.html). Each API claim was then checked by introspection or render on 0.22.1.
- Gallery scenes worth reading for technique: `MovingAngle` (tracker → `Angle` via `become`), `ArgMinExample` (tracker-driven dot on a graph), `GraphAreaPlot` (`get_area` with `bounded_graph`), `PolygonOnAxes` (`always_redraw` tied to axes), `FollowingGraphCamera` (frame tracking plus `Restore`), `MovingZoomedSceneAround` (`ZoomedScene` inset), `SineCurveUnitCircle` (`dt`-driven linked motion).
- SoME-era CE codebases reviewed for [production.md](production.md). Licences: Polylog repos are MIT; `xiaoxiae/videos` is GPL-3.0; Winstein and Vermeeren repos have no licence (all rights reserved). Ideas only, no code copied. Polylog's SoME1 and SoMEπ standing is inferred, not confirmed by an official results page. No CE source was found for most SoME winners.

## ManimGX (2026-11-03)

- [Repository](https://github.com/academa-labs/manimgx) (MIT code; native wheels GPL-3.0-or-later as a whole because of x264), [documentation](https://manimgx.academa.ai), [Coming from Manim CE](https://manimgx.academa.ai/user-guide/coming-from-manim-ce/), [agent primer](https://manimgx.academa.ai/llms.txt), and its own `skills/manimgx/SKILL.md`.
- Tested **0.1.1** on macOS (Apple silicon) against CE 0.22.1: the original CE examples, three heavy benchmark scenes, and a real 156 s 2D explainer, rendered on both engines and compared frame by frame. Easing exports, font fallback, variable-frame-rate output, and overlay layout warnings were checked directly. See [manimgx.md](manimgx.md). Recheck on each ManimGX release; it is new and changes quickly.
- Reference gallery (2026-11-03): the nine ManimGX README films (`examples/`, commit `1fb4dd7`, MIT) were rendered on ManimGX. Six were adapted for CE 0.22.1. Three use GX-specific meshes. See [gallery.md](gallery.md). Copies with SPDX headers and the MIT notice are in `assets/examples/gallery/`.
