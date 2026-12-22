"""Deterministic, untrained causal self-attention data used by all scenes."""
from functools import lru_cache

import numpy as np

TOKENS = ("The", "cat", "sat", "on", "the", "mat")
N, D_MODEL, D_KEY, D_VALUE, HEADS = 6, 4, 3, 2, 12
QUERY = 2


def softmax_rows(scores, allowed):
    scores, allowed = np.asarray(scores, dtype=float), np.asarray(allowed, dtype=bool)
    if scores.ndim != 2 or scores.shape != allowed.shape:
        raise ValueError("Scores and mask must have the same two-dimensional shape")
    if not np.isfinite(scores).all() or not allowed.any(axis=1).all():
        raise ValueError("Scores must be finite and each row must allow a key")
    masked = np.where(allowed, scores, -np.inf)
    exponentials = np.exp(masked - masked.max(axis=1, keepdims=True))
    return exponentials / exponentials.sum(axis=1, keepdims=True)


def compute_head(x, wq, wk, wv):
    q, k, v = x @ wq, x @ wk, x @ wv
    scores = q @ k.T / np.sqrt(q.shape[1])
    allowed = np.tril(np.ones(scores.shape, dtype=bool))
    weights = softmax_rows(scores, allowed)
    return dict(q=q, k=k, v=v, scores=scores, allowed=allowed,
                weights=weights, output=weights @ v, wq=wq, wk=wk, wv=wv)


@lru_cache(maxsize=1)
def data():
    rng = np.random.default_rng(19)
    x = rng.normal(size=(N, D_MODEL))
    heads = [compute_head(x, rng.normal(size=(D_MODEL, D_KEY))/2,
                          rng.normal(size=(D_MODEL, D_KEY))/2,
                          rng.normal(size=(D_MODEL, D_VALUE))/2) for _ in range(HEADS)]
    joined = np.concatenate([h["output"] for h in heads], axis=1)
    wo = rng.normal(size=(HEADS * D_VALUE, D_MODEL)) / np.sqrt(HEADS * D_VALUE)
    return dict(x=x, heads=heads, joined=joined, wo=wo, output=joined @ wo)
