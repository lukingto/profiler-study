"""Dense Euclidean pairwise-distance workload."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import pairwise_distances


def setup(params: dict[str, Any]) -> dict[str, Any]:
    rows_x = int(params.get("rows_x", 1_200))
    rows_y = int(params.get("rows_y", 900))
    features = int(params.get("features", 64))
    seed = int(params.get("seed", 2026))
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows_x, features))
    y = rng.normal(size=(rows_y, features))

    # Compute a small independent oracle outside the timed region.
    sample_x = x[:3]
    sample_y = y[:4]
    expected_sample = np.sqrt(
        np.maximum(
            np.sum(sample_x * sample_x, axis=1)[:, None]
            + np.sum(sample_y * sample_y, axis=1)[None, :]
            - 2 * sample_x @ sample_y.T,
            0,
        )
    )
    return {"x": x, "y": y, "expected_sample": expected_sample}


def run(state: dict[str, Any]) -> np.ndarray:
    return pairwise_distances(state["x"], state["y"], metric="euclidean", n_jobs=1)


def validate(state: dict[str, Any], result: np.ndarray) -> dict[str, Any]:
    expected_shape = (state["x"].shape[0], state["y"].shape[0])
    sample_matches = np.allclose(
        result[:3, :4],
        state["expected_sample"],
        rtol=1e-10,
        atol=1e-10,
    )
    ok = result.shape == expected_shape and np.isfinite(result).all() and sample_matches
    return {
        "ok": bool(ok),
        "shape": list(result.shape),
        "sample_checksum": float(result[:3, :4].sum()),
        "sample_matches_oracle": bool(sample_matches),
    }
