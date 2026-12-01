"""Experiment manifest parsing and validation."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when an experiment manifest is invalid."""


@dataclass(frozen=True)
class WorkloadConfig:
    name: str
    path: Path
    params: dict[str, Any]
    warmups: int
    repeats: int
    profile_repeats: int
    timeout_seconds: float


@dataclass(frozen=True)
class ExperimentConfig:
    name: str
    manifest_path: Path
    target_checkout: Path
    results_dir: Path
    workloads: tuple[WorkloadConfig, ...]

    def workload(self, name: str) -> WorkloadConfig:
        for workload in self.workloads:
            if workload.name == name:
                return workload
        choices = ", ".join(item.name for item in self.workloads)
        raise ConfigError(f"unknown workload {name!r}; choose one of: {choices}")


def _positive_int(value: Any, field: str, *, allow_zero: bool = False) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError(f"{field} must be an integer")
    minimum = 0 if allow_zero else 1
    if value < minimum:
        raise ConfigError(f"{field} must be >= {minimum}")
    return value


def _positive_number(value: Any, field: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        raise ConfigError(f"{field} must be a positive number")
    return float(value)


def load_config(path: str | Path, *, target_override: str | Path | None = None) -> ExperimentConfig:
    manifest_path = Path(path).expanduser().resolve()
    if not manifest_path.is_file():
        raise ConfigError(f"manifest does not exist: {manifest_path}")

    with manifest_path.open("rb") as handle:
        raw = tomllib.load(handle)

    base = manifest_path.parent
    experiment = raw.get("experiment", {})
    defaults = raw.get("defaults", {})
    workload_rows = raw.get("workloads", [])

    name = experiment.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("experiment.name must be a non-empty string")

    raw_target = (
        target_override if target_override is not None else experiment.get("target_checkout")
    )
    if not isinstance(raw_target, (str, Path)):
        raise ConfigError("experiment.target_checkout must be a path")
    target_checkout = Path(raw_target).expanduser()
    if not target_checkout.is_absolute():
        target_checkout = (base / target_checkout).resolve()
    else:
        target_checkout = target_checkout.resolve()

    raw_results = experiment.get("results_dir", "../results")
    if not isinstance(raw_results, str):
        raise ConfigError("experiment.results_dir must be a path string")
    results_dir = Path(raw_results).expanduser()
    if not results_dir.is_absolute():
        results_dir = (base / results_dir).resolve()

    if not isinstance(workload_rows, list) or not workload_rows:
        raise ConfigError("at least one [[workloads]] entry is required")

    seen: set[str] = set()
    workloads: list[WorkloadConfig] = []
    for index, row in enumerate(workload_rows):
        prefix = f"workloads[{index}]"
        if not isinstance(row, dict):
            raise ConfigError(f"{prefix} must be a table")
        workload_name = row.get("name")
        if not isinstance(workload_name, str) or not workload_name:
            raise ConfigError(f"{prefix}.name must be a non-empty string")
        if workload_name in seen:
            raise ConfigError(f"duplicate workload name: {workload_name}")
        seen.add(workload_name)

        raw_path = row.get("path")
        if not isinstance(raw_path, str):
            raise ConfigError(f"{prefix}.path must be a string")
        workload_path = Path(raw_path).expanduser()
        if not workload_path.is_absolute():
            workload_path = (base / workload_path).resolve()

        params = row.get("params", {})
        if not isinstance(params, dict):
            raise ConfigError(f"{prefix}.params must be a table")

        workloads.append(
            WorkloadConfig(
                name=workload_name,
                path=workload_path,
                params=params,
                warmups=_positive_int(
                    row.get("warmups", defaults.get("warmups", 2)),
                    f"{prefix}.warmups",
                    allow_zero=True,
                ),
                repeats=_positive_int(
                    row.get("repeats", defaults.get("repeats", 7)),
                    f"{prefix}.repeats",
                ),
                profile_repeats=_positive_int(
                    row.get("profile_repeats", defaults.get("profile_repeats", 3)),
                    f"{prefix}.profile_repeats",
                ),
                timeout_seconds=_positive_number(
                    row.get("timeout_seconds", defaults.get("timeout_seconds", 120)),
                    f"{prefix}.timeout_seconds",
                ),
            )
        )

    return ExperimentConfig(
        name=name,
        manifest_path=manifest_path,
        target_checkout=target_checkout,
        results_dir=results_dir,
        workloads=tuple(workloads),
    )


def validate_runtime_paths(config: ExperimentConfig, workload: WorkloadConfig) -> None:
    if not config.target_checkout.is_dir():
        raise ConfigError(f"target checkout does not exist: {config.target_checkout}")
    if not workload.path.is_file():
        raise ConfigError(f"workload file does not exist: {workload.path}")
