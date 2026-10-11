# Render and review

Commands below target CE 0.22.0. Run from the project directory with its environment.

```sh
# Preview file: low quality, no auto-opening a player
uv run python -m manim render --renderer cairo -ql scenes.py SecantToTangent
# Delivery: 1080p, 30 fps
uv run python -m manim render --renderer cairo -r 1920,1080 --fps 30 --format mp4 scenes.py SecantToTangent
# Last-frame composition check (not a motion check)
uv run python -m manim render -ql --format png scenes.py SecantToTangent
# Transparent video: choose an alpha-capable format
uv run python -m manim render -ql -t --format mov scenes.py SecantToTangent
```

Set `--media_dir` to a task-owned output directory when needed. Configuration starts with Manim's defaults and user config, then the local config and CLI/programmatic overrides. In the tested 0.22.0 source, default local discovery uses `Path("manim.cfg")` in the working directory, despite guide wording suggesting the scene directory. Run from the project directory or explicitly pass `--config_file /path/to/manim.cfg` when rendering a scene elsewhere. Do not change user-global configuration to style one project. A scene's Python code can override a CLI choice; inspect it when output dimensions surprise you.

Use `-n START,END` for a focused animation segment after checking installed CLI semantics. A segment is a diagnostic render, not a complete delivery. `--disable_caching` can resolve a suspected stale preview; avoid broad cache deletion. `--save_sections` pairs with `next_section()` for editing workflows. Do not assume a skipped or empty section produces a usable clip.

`--format auto` normally selects MP4, or MOV with transparency. Static scenes without `play` or `wait` fall back to PNG in auto mode; explicit video formats require a timeline. `--format png-sequence` writes all frames; `png` writes only the last frame. For transparency verify an alpha-capable codec/pixel format and the exported file, not just the scene background setting. GIF has limited color and transparency; it is a preview option, not the default master.

## Inspect an actual video

The helper uses PyAV and Pillow, not a system FFmpeg executable:

```sh
uv run python /absolute/path/to/skill/scripts/inspect_video.py /absolute/path/to/video.mp4 --out /absolute/path/to/new-review-directory --count 9
# To inspect exact narrative moments, supply seconds instead:
uv run python /absolute/path/to/skill/scripts/inspect_video.py /absolute/path/to/video.mp4 --out /absolute/path/to/another-review-directory --times 0.5,3,5.5,8
```

The output directory must not exist, preventing accidental overwrite of another review. It emits `contact-sheet.jpg`, full-size PNG samples, and `inspection.json` containing decoded frame count, timestamps, dimensions, nominal frame rate, duration estimate, and audio-stream presence. It decodes the whole video to expose decoding errors; long renders may take time. Audio presence does not establish intelligibility or sync. RGB samples do not verify alpha.

Inspect samples with the host's image viewer. Check labels at full resolution, frame bounds, spacing, occlusion, visual continuity, and that dependent objects follow their parameters. Review both the opening and the conclusion. Choose more samples around mathematical transitions. When playback is available, inspect motion, pacing, holds, and audio sync. Do not claim playback review based on contact sheets.

Keep a small render record for a substantial deliverable: exact command, Manim/Python versions, source revision or hash, output path, and checks performed. Retain the editable source, configuration, and lockfile. Cache files and partial movies are not substitutes for the final export.

Sources: [output settings](https://docs.manim.community/en/stable/tutorials/output_and_config.html), [configuration](https://docs.manim.community/en/stable/guides/configuration.html).
