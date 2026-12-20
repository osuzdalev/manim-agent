# Render and review

The examples use CE 0.22.1 and Cairo. Work in a writable directory and inspect the scene before executing it.

## Start from a complete example

Run the first command from the parent directory, replacing the script path with the installed skill location. The project creator is a standard-library utility for Python 3.11+. It copies only the selected files, refuses existing destinations and never executes the copied code.

```sh
python3 /absolute/path/to/skill/scripts/studio.py new lesson --example paths
cd lesson
uv sync
uv run python tools/doctor.py
uv run python tools/studio.py render paths.py PathsToTheMiddle
uv run python tools/studio.py render paths.py PathsToTheMiddle --final
```

Other choices are `mirror`, `sunflower`, `tower`, `beats`, `starter` and `all`. For the minimal starter, render `scenes.py SecantToTangent`. The project generator has no account, model, or speech-service requirement. The full films use LaTeX. For optional voice input see [sound](sound.md).

The render helper uses the selected Python interpreter. It checks the class name before invoking CE, avoiding a silent fallback to the only scene in a file. It records the command and input hashes, verifies the complete movie and keeps the SRT, inspection JSON and contact sheet. Use `--out path/to/new-run` for a specific directory or let the helper create a fresh one under `renders/`. A failed render retains its log. It never replaces a prior run. The helper is meant for ordinary single-file CE classes and renders. Use the native CLI for existing custom output paths, nested packages, unusual scene discovery, transparency or other renderers.

## Native CE commands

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

Set `--media_dir` to a task-owned output directory when needed. Configuration starts with Manim's defaults and user config, then the local config and CLI/programmatic overrides. In the tested 0.22.1 source, default local discovery uses `Path("manim.cfg")` in the working directory, despite guide wording suggesting the scene directory. Run from the project directory or explicitly pass `--config_file /path/to/manim.cfg` when rendering a scene elsewhere. Do not change user-global configuration to style one project. A scene's Python code can override a CLI choice; inspect it when output dimensions surprise you.

Use `-n START,END` for a focused animation segment after checking installed CLI semantics. A segment is a diagnostic render, not a complete delivery. `--disable_caching` can resolve a suspected stale preview; avoid broad cache deletion. `--save_sections` pairs with `next_section()` for editing workflows. Do not assume a skipped or empty section produces a usable clip.

`--format auto` normally selects MP4, or MOV with transparency. Static scenes without `play` or `wait` fall back to PNG in auto mode; explicit video formats require a timeline. `--format png-sequence` writes all frames; `png` writes only the last frame. For transparency verify an alpha-capable codec/pixel format and the exported file, not just the scene background setting. GIF has limited color and transparency; it is a preview option, not the default master.

## Inspect an actual video

The helper uses PyAV, NumPy and Pillow. No system FFmpeg executable is needed.

```sh
uv run python /absolute/path/to/skill/scripts/inspect_video.py /absolute/path/to/video.mp4 --out /absolute/path/to/new-review-directory --count 9
# To inspect exact narrative moments, supply seconds instead:
uv run python /absolute/path/to/skill/scripts/inspect_video.py /absolute/path/to/video.mp4 --out /absolute/path/to/another-review-directory --times 0.5,3,5.5,8
# Use the midpoint of each cue and longer gaps in a new review folder
uv run python tools/inspect_video.py /absolute/path/to/movie.mp4 --out cue-review --cues PathsToTheMiddle.json
```

The output directory must not exist, preventing accidental overwrite of another review. It emits `contact-sheet.jpg`, full-size PNG samples, and `inspection.json` containing decoded frame count, timestamps, dimensions, nominal frame rate, duration estimate, and audio-stream presence. It decodes the whole video to expose decoding errors; long renders may take time. The script option accepts JSON like `{"duration":4.0,"lines":[[0.2,2.1,"Which path?"],[2.2,3.8,"[Soft chord]"]]}`. Use increasing nonoverlapping seconds. Bracketed descriptions are excluded from the speech estimate. The helper caps the samples at 24 and reports the estimated spoken words per elapsed minute and any dense captions. A cue sheet describes an edit, not a transcription of the actual recording.

The motion scan examines a 160 × 90 grayscale version of every frame. It marks long near-still intervals, dark spans, a bright outer border and the time of the largest change. Review those positions in context. Dim edges, tiny pointers and subtle shifts can be missed. Deliberate holds and camera crops are often correct. A second decode checks the first audio stream and reports sample rate, channels, level, duration and starting offset. Investigate silent streams, little headroom and unexpected differences in duration. RGB samples do not verify alpha. A sound-level report cannot verify synchronization or intelligibility.

Inspect samples with the host's image viewer. Check labels at full resolution, frame bounds, spacing, occlusion, visual continuity, and that dependent objects follow their parameters. Review both the opening and the conclusion. Choose more samples around mathematical transitions. When playback is available, inspect motion, pacing, holds, and audio sync. Do not claim playback review based on contact sheets.

Keep a small render record for a substantial deliverable: exact command, Manim/Python versions, source revision or hash, output path, and checks performed. Retain the editable source, configuration, and lockfile. Cache files and partial movies are not substitutes for the final export.

Sources: [output settings](https://docs.manim.community/en/stable/tutorials/output_and_config.html), [configuration](https://docs.manim.community/en/stable/guides/configuration.html).
