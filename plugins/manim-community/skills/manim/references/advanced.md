# Cameras, 3D, performance, and audio

## Cameras

For a 2D zoom/pan use `MovingCameraScene` and animate `self.camera.frame`. Save and restore the frame when returning to an overview. Reconsider text size under zoom; a camera move can turn a readable label into a crop.

For 3D use `ThreeDScene`, `ThreeDAxes`, `Surface`, and the public `set_camera_orientation`, `move_camera`, and ambient rotation methods. Angles are radians; multiply degree values by `DEGREES`. Put screen-space titles and equations in `add_fixed_in_frame_mobjects`; world-attached labels may need fixed orientation. Do not assume the 2D camera's frame API works identically in 3D or with OpenGL.

Start surfaces at modest resolution. Test occlusion, mesh density, orientation, and apparent scale from the actual camera. Cairo and OpenGL have different capabilities and behavior; render on the backend being delivered. Switching to OpenGL is not automatically a speed improvement.

In CE 0.22's Cairo 3D camera, fixed-in-frame registration includes the current mobject family. `DecimalNumber.set_value()` rebuilds glyph children, and a `Transform` between different captions can change the family too. Newly created glyphs may then be projected into 3D instead of staying on the screen. For a changing fixed-screen number, remove its old family with `self.camera.remove_fixed_in_frame_mobjects(number)`, update its value and position, then register its new family with `self.camera.add_fixed_in_frame_mobjects(number)`. For caption changes, fade between separately registered text objects instead of morphing their glyph families. Verify intermediate video frames; a correct static final frame can conceal the problem. This behavior was reproduced and corrected in the Lorenz test on Cairo; do not assume the same registration mechanics for another renderer.

## Performance

Measure a representative low-quality render before optimizing. Common costs are reconstructing objects in every updater, LaTeX compilation, excessive graph samples, large surface meshes, high frame rate/resolution, and encoding. Precompute invariant numerical data. Reuse vector objects and update their points when possible. Keep ordinary caching during iteration; disable it only to diagnose cache problems.

Split a long production into scenes and use `next_section()` when editorial handoffs are needed. Preserve compatible resolution, fps, colors, and sound settings across concatenated clips. Avoid parallel writes into the same TeX/media/output locations.

## Sound and optional ecosystem integrations

For local audio, the public `add_sound` and `add_subcaption` methods provide timeline attachment. Verify actual duration and final synchronization. For requested narrated lessons, consult the current [Manim Voiceover documentation](https://voiceover.manim.community/) and test compatibility with the project's CE release before adding it. Upstream's voiceover guide is an entry point, not evidence that every provider or plugin has been tested against 0.22.0.

Likewise, presentation plugins such as slides integrations have independent version constraints. Inspect their current documentation only when that workflow is requested. Keep optional dependencies out of the core runtime until needed.

Sources: [3D scenes](https://docs.manim.community/en/stable/reference/manim.scene.three_d_scene.ThreeDScene.html), [moving camera](https://docs.manim.community/en/stable/reference/manim.scene.moving_camera_scene.MovingCameraScene.html), [voiceover guide](https://docs.manim.community/en/stable/guides/add_voiceovers.html).
