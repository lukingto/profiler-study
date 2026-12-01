"""Histogram gradient-boosting classifier training workload."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split


def setup(params: dict[str, Any]) -> dict[str, Any]:
    samples = int(params.get("samples", 30_000))
    features = int(params.get("features", 40))
    max_iter = int(params.get("max_iter", 60))
    seed = int(params.get("seed", 2026))
    x, y = make_classification(
        n_samples=samples,
        n_features=features,
        n_informative=max(2, features // 2),
        n_redundant=features // 5,
        class_sep=1.2,
        random_state=seed,
    )
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=seed,
        stratify=y,
    )
    return {
        "x_train": x_train,
        "x_test": x_test,
        "y_train": y_train,
        "y_test": y_test,
        "max_iter": max_iter,
        "seed": seed,
    }


def run(state: dict[str, Any]) -> np.ndarray:
    estimator = HistGradientBoostingClassifier(
        max_iter=state["max_iter"],
        learning_rate=0.1,
        max_leaf_nodes=31,
        early_stopping=False,
        random_state=state["seed"],
    )
    estimator.fit(state["x_train"], state["y_train"])
    return estimator.predict_proba(state["x_test"])


def validate(state: dict[str, Any], result: np.ndarray) -> dict[str, Any]:
    predicted = np.argmax(result, axis=1)
    accuracy = float(np.mean(predicted == state["y_test"]))
    probability_error = float(np.max(np.abs(result.sum(axis=1) - 1)))
    expected_shape = (state["x_test"].shape[0], 2)
    ok = (
        result.shape == expected_shape
        and np.isfinite(result).all()
        and probability_error < 1e-12
        and accuracy >= 0.75
    )
    return {
        "ok": bool(ok),
        "shape": list(result.shape),
        "accuracy": accuracy,
        "max_probability_sum_error": probability_error,
    }
