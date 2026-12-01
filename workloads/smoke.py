"""Dependency-free workload used to verify the harness itself."""

from __future__ import annotations

from typing import Any


def setup(params: dict[str, Any]) -> dict[str, int]:
    size = int(params.get("size", 20_000))
    if size < 1:
        raise ValueError("size must be positive")
    return {"size": size}


def run(state: dict[str, int]) -> int:
    return sum(value * value for value in range(state["size"]))


def validate(state: dict[str, int], result: int) -> dict[str, Any]:
    last = state["size"] - 1
    expected = last * (last + 1) * (2 * last + 1) // 6
    return {
        "ok": result == expected,
        "result": result,
        "expected": expected,
    }
