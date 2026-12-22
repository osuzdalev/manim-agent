# Porting older Manim code to CE 0.22

Much Manim code online is ManimGL (`from manimlib import *`, 3Blue1Brown's library) or pre-0.15 CE. This plugin targets CE only. Treat old code as a description of an idea and reimplement it in CE. Never mix `manimlib` imports into a CE project. Check the license before reusing any of it; unlicensed code is all rights reserved.

## Recognise the dialect

| Clue | Dialect |
| --- | --- |
| `from manimlib import *`, `from manimlib.imports import *` | ManimGL / pre-fork 3b1b |
| `CONFIG = {...}` class dicts, `GraphScene`, `TexMobject`, `TextMobject`, `ShowCreation` | pre-2021 manimlib or very early CE |
| `self.play(mob.shift, UP)`, `self.play(tracker.set_value, 3)` | old method-passing play syntax |
| `self.frame`, `frame.reorient`, `fix_in_frame()`, `TexText`, `ParametricCurve` | ManimGL |
| `from manim import *` with `axes.plot`, `Create`, `MathTex` | CE |

## Preferred spellings on 0.22.1

Some older names, including `ApplyMethod`, remain available.

| Old | CE 0.22 |
| --- | --- |
| `ShowCreation` | `Create` |
| `TexMobject` / GL `Tex` (math) | `MathTex` |
| `TextMobject` / `TexText` | `Tex` (LaTeX text) or `Text` (Pango) |
| `GraphScene` + `get_graph` | `Axes(...)` + `axes.plot(f, x_range=...)` |
| `ParametricCurve`, `ParametricFunction(t_min=…, t_max=…)` | `ParametricFunction(f, t_range=[a, b, step])` or `axes.plot_parametric_curve` |
| `ParametricSurface(u_min=…, …)` | `Surface(func, u_range=[…], v_range=[…], resolution=(m, n))` |
| Enter from below or above | `FadeIn(m, shift=UP)` starts below and travels up. To enter from above, use `shift=DOWN`. |
| `self.play(m.method, arg)` / `ApplyMethod` | `self.play(m.animate.method(arg))` |
| `self.play(t.set_value, x)` | `self.play(t.animate.set_value(x))` |
| `self.frame` / `camera.frame` on a plain `Scene` | `MovingCameraScene` + `self.camera.frame` |
| GL `frame.reorient` / `set_euler_angles` | `ThreeDScene.set_camera_orientation` / `move_camera` |
| GL `mob.fix_in_frame()` | `self.add_fixed_in_frame_mobjects(mob)` |
| `CONFIG` dict | `__init__` kwargs, class attributes, or `setup()` |
| `scale_about_point(k, p)` | `scale(k, about_point=p)` |
| `Sector(outer_radius=…)` | `Sector(radius=…)`; rings use `AnnularSector(inner_radius, outer_radius)` |
| `Rotating(m, radians=…)` | `Rotating(m, angle=…)` (default `rate_func=linear`) |
| `Code(code=…, insert_line_no=…)` | `Code(code_string=…, add_line_numbers=…)` (rewritten API) |
| `set_camera_orientation(distance=…)` | `focal_distance=` (the old name is ignored without an error) |
| UpdateFromFunc tracers built by hand with `add_points_as_corners` | `TracedPath(point_func, dissipating_time=…)` |

## Behavioural differences that bite

- ManimGL's OpenGL camera can draw thousands of polygons cheaply ("2000 rectangles, trust the shaders"). CE's default Cairo renderer cannot: reduce counts, or merge pieces into one VMobject (see [techniques.md](techniques.md)).
- ManimGL updaters keyed to `self.time` keep running during `wait`. In CE, use `dt` updaters or `wait(frozen_frame=False)`.
- 3D text: GL fixes objects in frame per mobject. CE registers families in the 3D camera. See the fixed-in-frame notes in [advanced.md](advanced.md).
- Python 3.12+ warns on non-raw TeX strings like `"\cdot"`. Always use `r"..."`.
- Imports such as `manim.mobject.geometry` were split into submodules. Use `from manim import *` rather than deep imports.
