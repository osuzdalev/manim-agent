"""Independent integration refinement and mathematical invariants for the demo."""
import json
from pathlib import Path

import numpy as np
from lorenz import END_TIME, STARTS, TIMES, at_time, integrate, lorenz_rhs, trajectories
from manim import VMobject


def main():
    paths = trajectories()
    refined = np.stack([integrate(start, tighter=True) for start in STARTS])
    error = np.linalg.norm(paths - refined, axis=2)
    distances = np.linalg.norm(paths[0] - paths[1], axis=1)
    assert np.allclose(paths[:, 0], STARTS, atol=1e-13, rtol=0)
    assert np.isclose(distances[0], 0.001, atol=1e-12, rtol=0)
    assert error.max() < 1e-3, "Numerical error too large for this illustration"
    assert distances[-1] > 10
    assert distances[-1] / error.max() > 10000
    equilibria = [[0, 0, 0]] + [[s*np.sqrt(72), s*np.sqrt(72), 27] for s in (-1, 1)]
    for equilibrium in equilibria:
        assert np.linalg.norm(lorenz_rhs(0, equilibrium)) < 1e-12
    # The Lorenz vector field is equivariant under (x,y,z) -> (-x,-y,z).
    reflection = np.array([-1, -1, 1])
    for state in paths[0, ::200]:
        assert np.allclose(lorenz_rhs(0, state * reflection), lorenz_rhs(0, state) * reflection)
    # Check off-grid times: the path reveal and marker use the same time map.
    for path in paths:
        full = VMobject().set_points_as_corners(path)
        for time in (0.127, 1.234, 5.678, 9.876, 15.999):
            partial = VMobject().pointwise_become_partial(full, 0, time / END_TIME)
            assert np.allclose(partial.get_end(), at_time(path, time), atol=1e-10, rtol=0)
    report = {
        "passed": True, "simulation_duration": END_TIME, "samples_per_trajectory": len(TIMES),
        "initial_separation": float(distances[0]), "final_separation": float(distances[-1]),
        "maximum_separation": float(distances.max()), "max_refinement_difference": float(error.max()),
        "checks": ["solver success and finite output", "initial conditions", "tolerance and timestep refinement",
                   "visible separation dominates refinement difference", "three equilibria", "reflection symmetry",
                   "path endpoint and marker agree at off-grid physical times"],
        "interpretation": "Numerical illustration over a verified finite interval; not a proof of chaos or a long-term forecast.",
    }
    out = Path(__file__).parent / "numerical-checks.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
