# ManimGX for very large scenes

[ManimGX](https://github.com/academa-labs/manimgx) runs Manim CE's API on a Rust/wgpu GPU engine. Tested here: **0.1.1** against CE **0.22.1** on Apple silicon, 2026-11-03. Everything else in this skill still applies: the palette, storytelling, mathematical checks, and review loop.

## When to switch

CE is the default. Switch a scene to ManimGX when render time is the bottleneck:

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

Not available or different, as verified:

- **No camera-facing 3D labels.** `add_fixed_orientation_mobjects` does not exist; only `add_fixed_in_frame_mobjects` (HUD overlays). Keep scenes that need 3D labels which follow the camera on CE.
- **MP4 only.** `render` takes `-o`, `-r WxH`, `--fps`, `--preset`, `--crf`. There is no transparency (`-t`), PNG or PNG sequence, `-n` segment, `--save_sections` clip, or cache control. Use CE for transparent overlays and editor clips.
- **TeX is converted to Typst** (via mitex). Plain math works. LaTeX packages, `\def`, and `TexTemplate` preamble macros (the semantic colour macros in [production.md](production.md)) do not convert. Colour parts with `{{ }}` and `set_color` instead.
- **Fonts differ.** Text uses bundled Noto fonts, so line widths differ slightly. Re-check tight layouts.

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
