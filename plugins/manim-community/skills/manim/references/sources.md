# Sources and maintenance

Reviewed 2026-10-11. Baseline: Manim CE **v0.22.0**, release source commit `a6d5cc02b430fb57d22add51236b6406fbf19d91`.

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
- [Tagged implementation](https://github.com/ManimCommunity/manim/tree/v0.22.0/manim)

The earlier [Manim CE skill](https://github.com/adithya-s-k/manim_skill/tree/main/skills/manimce-best-practices) was reviewed for its CE examples, topic routing, and composition workflow. This package's instructions and examples were authored for the current CE release, rather than copying its rule collection. Its blanket Python 3.7+/external FFmpeg prerequisites and older CLI assumptions are not the baseline here.

Maintenance: check release notes; update the starter pin; inspect changes to public APIs, CLI/config, text engines, and renderer behavior; lock dependencies; render all included examples; review frames; run helper/package tests; record platform and test limits. An upstream adoption should additionally exercise supported OSes and requested renderers in CI.

## Complex CE examples

The earlier repository was inspected at `cef045011722d285692e3381d12d4d637da56e18`, especially the CE files `lorenz_attractor.py`, `attention/helpers.py`, and `attention/scenes.py`. Numerical spot checks confirmed the attention-normalization issue discussed in [complex-examples.md](complex-examples.md). This was a source review with targeted numerical checks, not a rendering certification of that collection. Follow only its `skills/manimce-best-practices/` subtree for implementation references.
