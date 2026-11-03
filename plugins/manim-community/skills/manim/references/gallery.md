# Reference gallery: the ManimGX README films

Nine short films from the [ManimGX examples](https://github.com/academa-labs/manimgx/tree/main/examples), each one numpy-only Python file of 100–470 lines. They are the cleanest public Manim-API code this skill has found: correct mathematics, one idea per film, every number on screen computed while the film plays. Copies are in [assets/examples/gallery](../assets/examples/gallery) (MIT, © 2026 Academa, Inc.; see its `NOTICE.md`), taken from commit `1fb4dd7`. Six render on both engines: CE by default, ManimGX with `MANIM_ENGINE=gx`. Three need ManimGX. Each file's header lists any change from upstream.

Read the film closest to the task before writing a scene from scratch. Copy structure and idioms, not the film.

Tested on CE 0.22.1 and ManimGX 0.1.1 (2026-11-03). Each film was rendered on both engines at 854×480, 15 fps, and compared frame by frame:

| Film | CE | Port needed for CE | Render 480p15, GX / CE |
| --- | --- | --- | --- |
| `LinearMaps` | same | none | 2.4 s / 10 s |
| `ComplexMaps` | same | none | 3.5 s / 8 s |
| `LorenzAttractor` | same | none | 4.8 s / 53 s |
| `QuadraticFormula` | same | terms passed as separate `MathTex` arguments | 1.3 s / 10 s |
| `DerivativeSlope` | same | formulas built from separate arguments, coloured by argument; no `get_parts_by_tex`, no glyph indices | 2.2 s / 20 s |
| `FourierPi` | correct π; the pen starts elsewhere | `MovingCameraScene` instead of `Scene` | 5.6 s / 8 s |
| `HeavyTop`, `HopfFibration`, `CatenoidHelicoid` | ManimGX only | (`MeshMobject`) | 7–9 s at 720p30 on GX |

`FourierPi` measures its curve from the π glyph. CE's TeX glyph and ManimGX's Typst glyph start and run differently, so the drawing order differs while the result is the same letter. Durations agree within two frames; values in mid-motion differ slightly because of the engines' timing semantics (see [manimgx.md](manimgx.md)).

Render: `manim render -qm assets/examples/gallery/linear_maps.py LinearMaps` (CE), or `MANIM_ENGINE=gx manimgx render …` (ManimGX).

## House style worth copying

- **The docstring states the claim.** Each file opens with the mathematics and the story in plain prose. `construct()` then reads as the script, with comments such as `# 5–9 s: dx shrinks toward 0` marking beats.
- **Constants with meaning, at the top.** `TERMS = 50  # the frequencies −TERMS … TERMS`, `UNIT = 1.75  # screen units per unit of the plane`. Colours are named by role (`I_HAT, J_HAT, AREA = GREEN, RED, YELLOW`; `SQUARE, STRIP, CORNER = BLUE, TEAL, YELLOW`) and never written inline twice.
- **The model is separate and real.** The films use an FFT of the glyph's outline, RK4 integration of the Lorenz system, a matrix applied to points, and conserved quantities of a heavy top. Readouts (`det`, slopes, curve lengths, the Gauss linking integral) are computed from the model each frame, not typed in.
- **One clock drives everything.** A single `ValueTracker` (`clock`, `theta`, `x`) is animated. Every mobject derives its state from it in an updater or in `UpdateFromAlphaFunc(group, lambda _, a: show(path(a)))`.
- **Typed, checked helpers.** The films use type hints, `zip(..., strict=True)`, and `assert len(eq.submobjects) == len(terms)`. A layout or TeX change fails loudly instead of mismatching silently.

## Techniques, by film

**Quadratic formula: named equation terms** (`quadratic_formula.py`)
- Each equation is a list of `(key, tex)` pairs. A small `MathTex` subclass wraps every term in `{{ }}` and maps `key → part`, so colour and correspondence follow the key, not glyph indices.
- `step(before, after, come_from=…)` handles each key in one of four ways: a shared key is `ReplacementTransform`ed, a key that comes out of the picture is `FadeTransform(shape.copy(), part)`, a new key fades in with a small shift, and a removed key fades out.
- `TransformFromCopy(term, rectangle)` turns algebra into area. A dashed outline is `Create`d before the corner piece fills in.

**Fourier π: rigid motion without rebuilding** (`fourier_pi.py`)
- The curve is measured from the glyph itself: `points.reshape(-1, 4, 3)` gives the cubic Béziers, which are sampled densely, resampled by arc length, and transformed with `np.fft.fft`.
- Each arrow's points are stored once. Per frame, the updater applies `base @ rotation.T + start` instead of building a new `Arrow`. It is cheap and the shape never jitters.
- The drawn curve is `path.pointwise_become_partial(full, 0, t)` from a precomputed `full` path.
- Camera follow: an updater on `self.camera.frame` (after `self.add(frame)`) scales the frame by a `close` tracker and divides every stroke width by the zoom, so lines keep their on-screen width. A `dt` updater keeps the clock running through the zoom.

**Linear maps: geometry is the model** (`linear_maps.py`)
- Copy the grid's points once. For each matrix, set `part.points = base @ lift.T` with the 2×2 matrix embedded in a 3×3 `lift`.
- Paths between matrices are functions of `t`: `straight(a, b)` interpolates entries, and `turning(a, angle)` stays a rotation throughout. Choose the path that tells the truth.
- No wobble:
  - Build the `DecimalMatrix` with its widest values (`-8.8`) so the brackets keep their size.
  - Pin each entry with `move_to(slot, aligned_edge=RIGHT)`.
  - Add `+ 0.0` to avoid showing `−0.0`.

**Derivative: a limit that reads as a limit** (`derivative.py`)
- `dx` is animated on a log tracker (`exp(log_dx)`), so the shrink from 1.6 to 0.01 looks even instead of stalling near zero.
- `always_redraw` is used only for small, cheap pieces: the secant, legs, dots, and a dashed drop line. The secant is clipped to the plot box (Liang–Barsky).
- `sign_color(s)` interpolates to white near zero slope. The traced graph of f′ is split at its zeros into green and red pieces.
- To move a readout, the film removes the value updater, moves the number, and re-adds the updater.

**Complex maps: a homotopy grid** (`complex_maps.py`)
- Grid lines are complex arrays. A frame at `t` draws `(1 − t)·z + t·f(z)`, which is simple and honest, and works for any numpy function (`np.exp`, `np.sin`).
- A ghost copy of the grid at opacity 0.18 keeps the starting grid visible. Each map goes there and back, and the label changes with `TransformMatchingTex`.

**Lorenz attractor: simulate first, then draw** (`lorenz_attractor.py`)
- Before drawing, the film runs settling steps, then integrates 8 starts 10⁻⁴ apart with RK4. It draws each path with `pointwise_become_partial` from one clock and puts a `Dot3D` head on each.
- The colour family comes from `color_gradient([...palette...], n)`. The film uses a slow `begin_ambient_camera_rotation(rate=0.05)`.
- HUD idiom: `add_fixed_in_frame_mobjects(eq)` then `self.remove(eq)` registers it as fixed, so it can be `Write`n later.

**ManimGX-only 3D** (`heavy_top.py`, `hopf_fibration.py`, `catenoid_helicoid.py`)
- These use `MeshMobject` (lit triangle meshes, per-vertex colours via `paint`, glass), which CE does not have. Read them for structure:
  - physics from conserved quantities (heavy top)
  - curves on surfaces built as parallel-transport tubes
  - a colour map computed from an invariant (Gaussian curvature)
  - HUD labels placed by projecting a 3D point through the camera's angles
  - every pairwise linking integral measured, not assumed
- On CE, approximate with `Surface` (`set_fill_by_value`, checkerboard) and thick `ParametricFunction` strokes, or render the shot on ManimGX ([manimgx.md](manimgx.md)).

## Palette note

The 2D films use Manim's built-in colours with one fixed meaning each, which matches this skill's palette rule. The lit 3D films and the catenoid's curvature map use custom hex stops. Keep the built-in palette for CE work, unless a data colour map is itself the point (curvature, density), and say so in the scene.
