# ManimGX for very large scenes

[ManimGX](https://github.com/academa-labs/manimgx) runs Manim CE's API on a Rust/wgpu GPU engine. Tested here: **0.1.1** against CE **0.22.1** on Apple silicon, 2026-11-03. Everything else in this skill still applies: the palette, storytelling, mathematical checks, and review loop.

## When to consider it

CE is the default for all scenes. Keep a project on CE unless the user requests GX or the project already uses it. In those cases the following workloads are worth comparing.

- Thousands of mobjects, or one mobject with thousands of subpaths.
- Large geometry rebuilt every frame (`become`, `always_redraw`).
- High-resolution `Surface`s and meshes, especially with camera motion.
- Particles and simulations, long 1080p60 or 4K renders, or many iterations of one heavy scene.

Measured at 1920×1080, 60 fps, wall clock from launch to finished MP4:

| Scene ([large_scenes.py](../assets/examples/large_scenes.py)), 5 s each | ManimGX | CE (Cairo) | Speed-up |
| --- | --- | --- | --- |
| `BigSurface`: 100×100 `Surface`, ambient camera rotation | 2.7 s | 503 s | **187×** |
| `ManyDots`: 2,500 separate `Dot`s, `LaggedStart` | 3.6 s | 27 s | 7.6× |
| `DenseChords`: 2,000 chords rebuilt with `become` every frame | 22 s | 79 s | 3.5× |
| A real 2D explainer: 156 s at 1080p30, `MovingCameraScene` with about 100 plays, dashed routes, `MoveAlongPath`, `Flash`, `Indicate`, frame zoom | 16 s | 98 s | 6× |

Frames from both engines matched. The gain depends on where the time goes. GPU rasterising (3D surfaces, meshes, camera motion) gains the most. Many mobjects gain well. Python work you do per frame (rebuilding geometry in an updater) runs at the same speed on both, so it caps the gain. Precompute it or keep per-frame Python small.

Small scenes barely benefit. At 480p15 the bundled examples took the same time on both engines; at 1080p60 ManimGX was about 3–4× faster. Do not port a small scene just for speed.

## Run without installing

ManimGX needs Python 3.13 or newer and its own environment. Typst typesetting, fonts, and H.264 encoding are bundled, so it needs no LaTeX and no FFmpeg. Pin the version:

```sh
uvx --python 3.13 --from manimgx==0.1.1 manimgx render scene.py MyScene -r 1280x720 --fps 30 -o draft.mp4
uvx --python 3.13 --from manimgx==0.1.1 manimgx inspect scene.py MyScene -t 0.5,end
# or a persistent command: uv tool install --python 3.13 "manimgx==0.1.1"
```

In a project, add `manimgx` to a Python 3.13+ environment instead of mixing it into the CE environment.

## Engine-neutral scene files

Most bundled scenes ran unchanged after the import swap. Select the engine with an environment variable so one file renders on both, and draft or compare on either:

```python
import os

if os.environ.get("MANIM_ENGINE") == "gx":
    from manimgx import *
else:
    from manim import *
import numpy as np  # ManimGX's star import does not provide np
```

```sh
manim render -qh scene.py MyScene                                                   # CE
MANIM_ENGINE=gx uvx --python 3.13 --from manimgx==0.1.1 manimgx render scene.py MyScene  # ManimGX
```

An explicit import list works the same way (`from manimgx import (...)`). Import easing functions by name, not through the module. ManimGX has no `rate_functions` module, but it exports every `ease_*` at the top level; CE's `from manim import *` exports none of them:

```python
if os.environ.get("MANIM_ENGINE") == "gx":
    from manimgx import ease_in_out_sine
else:
    from manim.utils.rate_functions import ease_in_out_sine
```

Name a font that every rendering machine has. With no font, or a font that is missing, the engines fall back differently. ManimGX bundles **Noto Sans** (verified), so `Text.set_default(font="Noto Sans")` is the portable choice. CE machines need Noto Sans installed (free, SIL OFL); without it CE silently substitutes the system sans. A Windows-only font such as "Segoe UI" turns serif on ManimGX and system sans on CE elsewhere.

Stay inside the shared subset below. If a scene needs a CE-only feature, keep it on CE or split it into separately rendered shots.

## Tested on 0.1.1

All six bundled examples were rendered on both engines at the same moments and compared frame by frame:

| Scene | Result |
| --- | --- |
| `PushInReveal` (frame updaters, `zoom_to`, `MovingCameraScene`) | Same |
| `LineIntegralCurtain` (3D, `Surface`, curtain unroll) | Same |
| `RollingCycloid` | Same; MathTex glyph spacing differs slightly (Typst) |
| `TimesTableSweep` | Same images; the tracker's in-between values differ slightly mid-play (k = 3.42 vs 3.53 at the same time) |
| `SierpinskiLoopZoom` | Same; the loop stays seamless |
| `EasedOrbit` | **Fails:** no `add_fixed_orientation_mobjects`. With it removed, the orbit matches, but 3D labels lie flat and turn edge-on |

Durations matched within one frame (ManimGX ends with an extra final frame).

A real 2.5-minute 2D explainer written for CE 0.22.1 also matched frame by frame after two edits: the import line and `rate_functions.ease_in_out_sine` → `ease_in_out_sine`. It used `MovingCameraScene`, `self.camera.frame.animate.set(width=…)`, `Text.set_default`, `DashedVMobject`, `MoveAlongPath` with a glow updater, `Flash`, `Indicate`, `ReplacementTransform`, `LaggedStart`, `FadeIn(shift=…)`, and a z-indexed veil.

Not available or different, as verified:

- **No camera-facing 3D labels.** `add_fixed_orientation_mobjects` does not exist; only `add_fixed_in_frame_mobjects` (HUD overlays). Keep scenes that need 3D labels which follow the camera on CE.
- **MP4 only.** `render` takes `-o`, `-r WxH`, `--fps`, `--preset`, `--crf`. There is no transparency (`-t`), PNG or PNG sequence, `-n` segment, `--save_sections` clip, or cache control. Use CE for transparent overlays and editor clips.
- **TeX is converted to Typst** (via mitex). Plain math works. LaTeX packages, `\def`, and `TexTemplate` preamble macros (the semantic colour macros in [production.md](production.md)) do not convert. Colour parts with `{{ }}` and `set_color` instead.
- **Fonts differ.** Text uses bundled Noto fonts, so line widths differ slightly. Re-check tight layouts. No font, or a missing one, falls back to a serif face (see above).
- **No `rate_functions` module.** `rate_functions.ease_in_out_sine` raises `ImportError`; import `ease_in_out_sine` directly.
- **ManimGX-only conveniences that break on CE.** Avoid these in engine-neutral files:
  - `self.camera.frame` in a plain `Scene`; on CE, use `MovingCameraScene`, which works on both.
  - `MathTex.get_parts_by_tex(…, substring=False)`; build parts as separate arguments.
  - `MeshMobject` (lit meshes, vertex colours).
  - `{{ }}` groups inside words.
  See [gallery.md](gallery.md) for tested ports.
- **Variable-frame-rate MP4.** Held frames are not repeated: the 156 s explainer had 3,085 frames instead of 4,695, with identical timing. Players handle this. For editors or upload targets that want constant frame rate, re-encode (verified to give 30/1 and the same duration):

  ```sh
  ffmpeg -i in.mp4 -vf fps=30 -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart out_cfr.mp4
  ```

- **Layout checks ignore overlays.** `inspect` and `render` count objects under a dimming veil (a near-opaque `Rectangle` drawn over a scene) as running through the text above it; the explainer's closing summary produced 259 such false problems. Confirm in the frames before "fixing" them.

Documented by ManimGX, but not exercised by the examples above. Check them when a scene depends on them:

- Simultaneous animations of one mobject **combine** (CE: the last one wins). In a `Succession`, each `.animate` starts where the previous one ended.
- **Updaters keep running** while an animation plays their mobject (CE suspends them). `dt` updaters run on their own clock, so results do not depend on frame rate.
- Every frame shows its exact time, including during waits.
- Rotations turn the mobject rigidly about one point.
- `{{ }}` makes a part anywhere in the string. A 9:16 frame is 8 units wide, not 4.5.
- `MovingCameraScene` is `Scene`. CE getters such as `get_width()` are properties (`width`), and old aliases (`ApplyMethod`, `ScaleInPlace`, `FadeToColor`) still work but are deprecated.
- Unknown keywords are mostly ignored at runtime. Run a type checker (`ty`) to catch typos.
- Built-ins: `self.say(...)` replaces manim-voiceover, `next_section` plus `manimgx present` replaces manim-slides, and `add_subcaption` writes `.srt`.

## Review on ManimGX

- `manimgx inspect` writes a storyboard of play endings, or the frames at `-t` times, and checks 2D layout: clipping, overlapping text, and small labels. It exits 1 on problems. Notes such as "a graph leaves the frame" are often intentional.
- 3D scenes get pictures but no layout checks.
- `render` writes the same storyboard beside the MP4.
- Still run `scripts/inspect_video.py` from the CE environment on the MP4 for decoded frames and metadata, and review motion as usual. A clean exit does not prove the picture is right.

Licensing: ManimGX's code is MIT, but its native wheels include x264, so the installed package as a whole is GPL-3.0-or-later. Rendered videos are not affected. Check before bundling ManimGX inside a distributed product.
