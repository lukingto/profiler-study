"""Isolated workload executor used by the parent harness."""

from __future__ import annotations

import argparse
import cProfile
import importlib.util
import json
import math
import statistics
import sys
import time
import traceback
from pathlib import Path
from types import ModuleType
from typing import Any


class WorkloadContractError(RuntimeError):
    """Raised when a workload does not implement the required API."""


def load_workload(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"skperf_workload_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise WorkloadContractError(f"cannot load workload: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for function in ("setup", "run", "validate"):
        if not callable(getattr(module, function, None)):
            raise WorkloadContractError(f"workload must define callable {function}(...)")
    return module


def summarize(durations: list[float]) -> dict[str, float | int]:
    if not durations:
        raise ValueError("cannot summarize an empty duration list")
    ordered = sorted(durations)
    percentile_index = math.ceil(0.95 * len(ordered)) - 1
    return {
        "count": len(durations),
        "min_seconds": min(durations),
        "max_seconds": max(durations),
        "mean_seconds": statistics.fmean(durations),
        "median_seconds": statistics.median(durations),
        "stdev_seconds": statistics.stdev(durations) if len(durations) > 1 else 0.0,
        "p95_seconds": ordered[percentile_index],
    }


def _validation(module: ModuleType, state: Any, result: Any) -> dict[str, Any]:
    validation = module.validate(state, result)
    if not isinstance(validation, dict):
        raise WorkloadContractError("validate() must return a JSON-serializable dictionary")
    if validation.get("ok") is not True:
        raise AssertionError(validation.get("message", "workload validation failed"))
    json.dumps(validation)
    return validation


def execute(
    workload_path: Path,
    params: dict[str, Any],
    phase: str,
    warmups: int,
    repeats: int,
    profile_repeats: int,
    profile_output: Path | None,
) -> dict[str, Any]:
    module = load_workload(workload_path)
    state = module.setup(params)

    if phase == "test":
        result = module.run(state)
        return {"phase": phase, "validation": _validation(module, state, result)}

    for _ in range(warmups):
        module.run(state)

    if phase == "benchmark":
        durations: list[float] = []
        result: Any = None
        for _ in range(repeats):
            started = time.perf_counter()
            result = module.run(state)
            durations.append(time.perf_counter() - started)
        return {
            "phase": phase,
            "durations_seconds": durations,
            "summary": summarize(durations),
            "validation": _validation(module, state, result),
        }

    if phase == "profile":
        if profile_output is None:
            raise ValueError("--profile-output is required for profile mode")
        profile_output.parent.mkdir(parents=True, exist_ok=True)
        profiler = cProfile.Profile()
        result = None
        profiler.enable()
        for _ in range(profile_repeats):
            result = module.run(state)
        profiler.disable()
        profiler.dump_stats(profile_output)
        return {
            "phase": phase,
            "profile_repeats": profile_repeats,
            "profile_file": str(profile_output),
            "validation": _validation(module, state, result),
        }

    raise ValueError(f"unsupported phase: {phase}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workload", type=Path, required=True)
    parser.add_argument("--params-json", required=True)
    parser.add_argument("--phase", choices=("test", "benchmark", "profile"), required=True)
    parser.add_argument("--warmups", type=int, default=0)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--profile-repeats", type=int, default=1)
    parser.add_argument("--profile-output", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = execute(
            args.workload,
            json.loads(args.params_json),
            args.phase,
            args.warmups,
            args.repeats,
            args.profile_repeats,
            args.profile_output,
        )
    except Exception as error:  # noqa: BLE001 - this is an isolated process boundary
        print(
            json.dumps(
                {
                    "ok": False,
                    "error_type": type(error).__name__,
                    "error": str(error),
                    "traceback": traceback.format_exc(),
                }
            )
        )
        return 1
    print(json.dumps({"ok": True, **payload}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
