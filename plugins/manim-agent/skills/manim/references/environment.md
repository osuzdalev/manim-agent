# Environment and upgrades

The verified baseline is Manim CE 0.22.1 on Python 3.12. CE requires Python 3.11 or newer. [Release 0.22.1](https://docs.manim.community/en/stable/changelog/0.22.1-changelog.html) fixes Pillow 13 image compatibility and expanding very short lines. Recheck the latest stable release when requested.

## Discover first

`manim-agent doctor` renders a short scene with text and a formula, typesets one LaTeX formula if LaTeX is installed, and reports which voice is ready. CE’s own `manim checkhealth` only looks for `manim`, `latex` and `dvisvgm` on the PATH, and stops to ask questions. `manim-agent setup --dry-run` shows what an install or update would change.

| In `~/.manim-agent` | What it is |
| --- | --- |
| `config.toml` | The user’s settings |
| `projects/` | Film sources, each with a disposable `.work` |
| `render/`, `voice/`, `effects/` | Private Python 3.12 environments, pinned in this skill’s `requirements/` |
| `app/`, `bin/` | The tools and the `manim-agent` command |

Set `MANIM_AGENT_HOME` to put it elsewhere. `manim-agent uninstall` removes the runtime and keeps settings and projects. For direct access to Manim, use `~/.manim-agent/render/.venv/bin/python -m manim`. In an existing project, use that project’s own environment. Never write outputs into the plugin cache.

## Dependencies are task-dependent

- **Apple silicon.** Every pinned compiled package has an arm64 wheel except Pycairo, which is compiled during setup. That needs `brew install cairo pkg-config` and Apple’s command line tools (`xcode-select --install`). The PyAV and ONNX Runtime wheels need macOS 14 or newer.
- **Rosetta.** An Intel uv or Python would build an environment that cannot load Homebrew’s arm64 cairo (`incompatible architecture`), so setup asks for an arm64 Python by name. An Intel Homebrew in `/usr/local` does not help. Install the one in `/opt/homebrew`.
- **Short PATH.** Apps opened from the Dock do not see Homebrew or MacTeX. `manim-agent` adds their usual folders itself. When you call Manim directly and get `No such file or directory: 'latex'`, add `/Library/TeX/texbin` to the PATH.
- **Linux.** ManimPango and Pycairo are compiled, so the Pango and Cairo headers are needed.
- `Text` and `MarkupText` use Pango and installed fonts. Query `manimpango.list_fonts()` when a requested font is missing.
- `MathTex`/`Tex` require a working TeX distribution, dvisvgm, and the packages used by the chosen template. MacTeX has them all, in `/Library/TeX/texbin`. BasicTeX and TinyTeX do not: the default template also needs `sudo tlmgr install standalone luatex85 preview dvisvgm`. For the font templates, see the [full package list](https://docs.manim.community/en/stable/installation/uv.html).
- `MathTypst`/`Typst` use the `typst` package, which setup installs with its compiler, so formulas work without LaTeX. See [formulas without LaTeX](math-and-text.md). Typst source is not LaTeX source; do not silently replace an existing TeX pipeline.
- Manim CE uses PyAV for encoding since 0.19; a separate FFmpeg executable is not a blanket requirement for current rendering. External editing or some audio integrations may still need it. The bundled video inspector uses PyAV and Pillow already provided by Manim.
- OpenGL needs a working graphics context; a headless host may not provide one. Use Cairo for ordinary file renders unless a feature or user calls for OpenGL.

## Upgrade deliberately

When latest is requested, check the official changelog and published package metadata, update the project's dependency declaration, regenerate its lock, and render representative scenes. Do not upgrade unrelated environments or replace another project's pin. Native tools need updating only if the selected version requires it or diagnostics expose a problem.

0.22 migration points:

| Old usage | Current usage |
| --- | --- |
| `--save_pngs` / `-g` | `--format png-sequence` |
| `--save_as_gif` / `-i` | `--format gif` |
| `--write_to_movie` | `--format auto` or explicit video format |
| `write_to_movie = False` | `format = none` |
| `save_last_frame` in config | `format = png` (`-s` still works) |
| `--force_window` | OpenGL `--live-preview` |
| `--flush_cache` | `manim cache clear scene.py SceneName`, with the same `-q` or `-r`/`--fps` as the render |
| `--custom_folders` | Individual directory settings |
| `[ffmpeg]` config section, `ffmpeg_loglevel` | `[media]`, `media_loglevel` |
| `-f` (open file browser) | `--show_in_file_browser` |

Also verified on 0.22.1: `--seed N` (or `seed` in config) makes `random`-based scenes reproducible; `--video-codec`, `--pixel-format`, and `--encoder-option KEY=VALUE` control encoding. `-o x.mov --format mp4` produces `x.mov.mp4`, so keep the extension and format consistent.

`--format png` now means last frame only. OpenGL writes media by default; `-p` opens the finished artifact. Output intent is captured at scene construction. Place both construction and render inside `tempconfig` when using the Python API. Use public scene methods rather than patching renderer/file-writer internals around the new `Manager`.

Sources: [installation](https://docs.manim.community/en/stable/installation/uv.html), [0.22 migration](https://docs.manim.community/en/stable/changelog/0.22.0-changelog.html), [0.19 encoding change](https://docs.manim.community/en/stable/changelog/0.19.0-changelog.html).
