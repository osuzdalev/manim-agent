"""Validate model invariants and displayed values before rendering."""
import json
import math
from pathlib import Path

import numpy as np
from model import D_MODEL, D_VALUE, HEADS, QUERY, N, compute_head, data, softmax_rows
from scipy.special import softmax


def main():
    d = data()
    errors = []
    for h in d["heads"]:
        a = h["weights"]
        assert np.isfinite(a).all() and np.isfinite(h["output"]).all()
        assert (a >= 0).all() and (a <= 1).all()
        assert np.allclose(a.sum(axis=1), 1, atol=1e-14, rtol=0)
        assert np.count_nonzero(np.triu(a, k=1)) == 0
        assert np.array_equal(a[0], np.array([1., 0, 0, 0, 0, 0]))
        ref = softmax(np.where(h["allowed"], h["scores"], -np.inf), axis=1)
        errors.append(float(np.max(np.abs(a-ref))))
        assert np.allclose(a, ref, atol=1e-14, rtol=0)
        assert np.allclose(a, softmax_rows(h["scores"] + 10000, h["allowed"]), atol=1e-11)
        # Perturb only future tokens: earlier causal outputs must not change.
        altered = d["x"].copy()
        altered[QUERY+1:] += 100
        other = compute_head(altered, h["wq"], h["wk"], h["wv"])
        assert np.allclose(other["output"][:QUERY+1], h["output"][:QUERY+1], atol=1e-12)
    h = d["heads"][0]
    terms = [math.exp(float(s)) for s in h["scores"][QUERY, :QUERY+1]]
    manual = sum(t/sum(terms)*v for t, v in zip(terms, h["v"][:QUERY+1]))
    assert np.allclose(manual, h["output"][QUERY], atol=1e-14)
    assert d["joined"].shape == (N, HEADS*D_VALUE)
    assert d["output"].shape == (N, D_MODEL)
    expanded = sum(h["output"] @ d["wo"][i*D_VALUE:(i+1)*D_VALUE]
                   for i, h in enumerate(d["heads"]))
    assert np.allclose(expanded, d["output"], atol=1e-13)
    for scores, mask in [(np.zeros((2, 2)), np.zeros((2, 2), bool)),
                         (np.array([[np.nan]]), np.ones((1, 1), bool))]:
        try:
            softmax_rows(scores, mask)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid scores/mask accepted")
    result = dict(passed=True, heads=HEADS, tokens=N, query_row_one_based=QUERY+1,
                  displayed_scores=h["scores"][QUERY].tolist(),
                  displayed_weights=h["weights"][QUERY].tolist(),
                  displayed_values=h["v"][:QUERY+1].tolist(),
                  displayed_output=h["output"][QUERY].tolist(),
                  concatenated_shape=list(d["joined"].shape), final_shape=list(d["output"].shape),
                  max_scipy_softmax_difference=max(errors),
                  checks=["finite values", "nonnegative row-stochastic weights", "causal mask orientation",
                          "first-token self-only attention", "independent SciPy softmax", "large row-shift stability",
                          "future-token perturbation invariance", "manual weighted sum",
                          "concatenation dimensions", "output projection block identity", "invalid mask rejection"])
    Path(__file__).with_name("numerical-checks.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
