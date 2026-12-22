# Lorenz attractor

Two solutions start 0.001 apart, at `(10, 10, 10)` and `(10, 10, 10.001)`. One clock drives both paths, their markers, the timer and a logarithmic plot of the distance between them.

```sh
PY=~/.manim-agent/render/.venv/bin/python
$PY examples/lorenz/check_numerics.py
$PY -m manim render -ql --config_file examples/lorenz/manim.cfg --media_dir /tmp/lorenz examples/lorenz/lorenz.py LorenzSensitivity
```

`check_numerics.py` compares the solution with a stricter integration. The final separation is about 43, far above the numerical difference of about 0.00006.
