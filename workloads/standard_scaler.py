"""Repeated dense StandardScaler fit/transform workload."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.preprocessing import StandardScaler


def setup(params: dict[str, Any]) -> dict[str, Any]:
    rows = int(params.get("rows", 80_000))
    features = int(params.get("features", 48))
    seed = int(params.get("seed", 2026))
    rng = np.random.default_rng(seed)
    location = rng.uniform(-20, 20, size=features)
    scale = rng.uniform(0.5, 8, size=features)
    data = rng.normal(loc=location, scale=scale, size=(rows, features))
    return {"data": data}


def run(state: dict[str, Any]) -> np.ndarray:
    return StandardScaler(copy=True).fit_transform(state["data"])


def validate(state: dict[str, Any], result: np.ndarray) -> dict[str, Any]:
    expected_shape = state["data"].shape
    max_abs_mean = float(np.max(np.abs(result.mean(axis=0))))
    max_std_error = float(np.max(np.abs(result.std(axis=0) - 1)))
    ok = (
        result.shape == expected_shape
        and np.isfinite(result).all()
        and max_abs_mean < 1e-10
        and max_std_error < 1e-10
    )
    return {
        "ok": bool(ok),
        "shape": list(result.shape),
        "max_abs_mean": max_abs_mean,
        "max_std_error": max_std_error,
    }
