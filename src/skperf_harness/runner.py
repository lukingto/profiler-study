"""Parent-side orchestration and experiment artifact capture."""

from __future__ import annotations

import json
import os
import platform
import pstats
import shutil
import subprocess
import sys
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from .config import ExperimentConfig, WorkloadConfig, validate_runtime_paths

PHASES = ("test", "benchmark", "profile")


def _git(checkout: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(checkout), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )


def git_metadata(checkout: Path) -> tuple[dict[str, Any], str | None]:
    commit = _git(checkout, "rev-parse", "HEAD")
    status = _git(checkout, "status", "--porcelain=v1")
    if commit.returncode != 0 or status.returncode != 0:
        return (
            {
                "available": False,
                "error": (commit.stderr or status.stderr).strip(),
            },
            None,
        )
    diff = _git(checkout, "diff", "--binary", "HEAD")
    return (
        {
            "available": True,
            "commit": commit.stdout.strip(),
            "dirty": bool(status.stdout),
            "status_porcelain": status.stdout.splitlines(),
        },
        diff.stdout if diff.returncode == 0 and diff.stdout else None,
    )


def environment_metadata() -> dict[str, Any]:
    packages: dict[str, str] = {}
    for package in ("numpy", "scipy", "scikit-learn", "threadpoolctl"):
        try:
            packages[package] = version(package)
        except PackageNotFoundError:
            packages[package] = "not-installed"
    thread_variables = (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
    )
    return {
        "python": sys.version,
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "packages": packages,
        "thread_controls": {name: os.environ.get(name) for name in thread_variables},
    }


def profile_text(profile_path: Path, limit: int = 40) -> str:
    import io

    output = io.StringIO()
    stats = pstats.Stats(str(profile_path), stream=output)
    stats.strip_dirs().sort_stats("cumulative").print_stats(limit)
    return output.getvalue()


def _worker_command(
    workload: WorkloadConfig,
    phase: str,
    profile_path: Path,
) -> list[str]:
    command = [
        sys.executable,
        "-m",
        "skperf_harness.worker",
        "--workload",
        str(workload.path),
        "--params-json",
        json.dumps(workload.params, sort_keys=True),
        "--phase",
        phase,
        "--warmups",
        str(workload.warmups),
        "--repeats",
        str(workload.repeats),
        "--profile-repeats",
        str(workload.profile_repeats),
    ]
    if phase == "profile":
        command.extend(("--profile-output", str(profile_path)))
    return command


def execute_phase(
    config: ExperimentConfig,
    workload: WorkloadConfig,
    phase: str,
    profile_path: Path,
) -> dict[str, Any]:
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(config.target_checkout), existing_pythonpath) if item
    )
    command = _worker_command(workload, phase, profile_path)
    try:
        process = subprocess.run(
            command,
            cwd=config.target_checkout,
            env=env,
            capture_output=True,
            text=True,
            timeout=workload.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        return {
            "phase": phase,
            "ok": False,
            "timed_out": True,
            "timeout_seconds": workload.timeout_seconds,
            "stdout": error.stdout or "",
            "stderr": error.stderr or "",
        }

    payload: dict[str, Any] | None = None
    stdout_lines = process.stdout.splitlines()
    if stdout_lines:
        try:
            parsed = json.loads(stdout_lines[-1])
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            pass

    result = {
        "phase": phase,
        "ok": process.returncode == 0 and bool(payload and payload.get("ok")),
        "returncode": process.returncode,
        "stdout": "\n".join(stdout_lines[:-1]) if payload else process.stdout,
        "stderr": process.stderr,
    }
    if payload:
        result["worker"] = payload
    else:
        result["parse_error"] = "worker did not emit a JSON result"
    return result


def run_experiment(
    config: ExperimentConfig,
    workload: WorkloadConfig,
    *,
    variant: str,
    iteration: int,
    phase: str,
    prompt_file: Path | None = None,
    notes_file: Path | None = None,
) -> tuple[Path, dict[str, Any]]:
    validate_runtime_paths(config, workload)
    if not variant or any(character in variant for character in ("/", "\\", "..")):
        raise ValueError("variant must be a non-empty path-safe name")
    if iteration < 0:
        raise ValueError("iteration must be >= 0")
    if phase not in (*PHASES, "all"):
        raise ValueError(f"unsupported phase: {phase}")
    manual_files: list[tuple[str, Path]] = []
    for label, source in (("prompt", prompt_file), ("notes", notes_file)):
        if source is not None:
            resolved = source.expanduser().resolve()
            if not resolved.is_file():
                raise ValueError(f"{label} file does not exist: {resolved}")
            manual_files.append((label, resolved))

    now = datetime.now(UTC)
    run_id = f"{now.strftime('%Y%m%dT%H%M%S.%fZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = (
        config.results_dir
        / config.name
        / variant
        / f"iteration-{iteration:03d}"
        / workload.name
        / run_id
    )
    run_dir.mkdir(parents=True, exist_ok=False)
    profile_path = run_dir / "profile.prof"

    git, diff = git_metadata(config.target_checkout)
    record: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "created_at": now.isoformat(),
        "experiment": config.name,
        "variant": variant,
        "iteration": iteration,
        "requested_phase": phase,
        "workload": {
            **asdict(workload),
            "path": str(workload.path),
        },
        "manifest": str(config.manifest_path),
        "target_checkout": str(config.target_checkout),
        "environment": environment_metadata(),
        "git": git,
        "phases": [],
    }
    inputs: dict[str, str] = {}
    for label, source in manual_files:
        destination = run_dir / f"{label}{source.suffix or '.txt'}"
        shutil.copyfile(source, destination)
        inputs[label] = destination.name
    if inputs:
        record["manual_inputs"] = inputs
    if diff:
        (run_dir / "target.diff").write_text(diff, encoding="utf-8")
        record["git"]["diff_file"] = "target.diff"

    phases = PHASES if phase == "all" else (phase,)
    for current_phase in phases:
        phase_result = execute_phase(config, workload, current_phase, profile_path)
        record["phases"].append(phase_result)
        if not phase_result["ok"]:
            break
        if current_phase == "profile" and profile_path.is_file():
            stats_path = run_dir / "profile.txt"
            stats_path.write_text(profile_text(profile_path), encoding="utf-8")

    record["ok"] = len(record["phases"]) == len(phases) and all(
        result["ok"] for result in record["phases"]
    )
    record_path = run_dir / "result.json"
    record_path.write_text(
        json.dumps(record, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    return record_path, record
