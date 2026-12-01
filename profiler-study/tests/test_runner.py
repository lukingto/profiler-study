import json
from pathlib import Path

from skperf_harness.config import ExperimentConfig, WorkloadConfig
from skperf_harness.runner import execute_phase, git_metadata, run_experiment


def make_config(tmp_path: Path, workload_path: Path, *, timeout: float = 10) -> ExperimentConfig:
    workload = WorkloadConfig(
        name="tiny",
        path=workload_path,
        params={"size": 200},
        warmups=1,
        repeats=3,
        profile_repeats=2,
        timeout_seconds=timeout,
    )
    return ExperimentConfig(
        name="unit",
        manifest_path=tmp_path / "manifest.toml",
        target_checkout=Path(__file__).parents[1],
        results_dir=tmp_path / "results",
        workloads=(workload,),
    )


def test_full_run_writes_append_only_artifacts(tmp_path: Path) -> None:
    smoke = Path(__file__).parents[1] / "workloads" / "smoke.py"
    config = make_config(tmp_path, smoke)
    prompt = tmp_path / "prompt.md"
    prompt.write_text("Optimize this workload.", encoding="utf-8")

    first_path, first = run_experiment(
        config,
        config.workloads[0],
        variant="baseline",
        iteration=0,
        phase="all",
        prompt_file=prompt,
    )
    second_path, second = run_experiment(
        config,
        config.workloads[0],
        variant="baseline",
        iteration=0,
        phase="test",
    )

    assert first["ok"]
    assert [item["phase"] for item in first["phases"]] == ["test", "benchmark", "profile"]
    assert first_path != second_path
    assert second["ok"]
    assert (first_path.parent / "profile.prof").is_file()
    assert "function calls" in (first_path.parent / "profile.txt").read_text(encoding="utf-8")
    assert (first_path.parent / "prompt.md").read_text(encoding="utf-8") == prompt.read_text(
        encoding="utf-8"
    )
    persisted = json.loads(first_path.read_text(encoding="utf-8"))
    assert persisted["workload"]["params"] == {"size": 200}
    assert persisted["git"]["available"] is True
    assert "scikit-learn" in persisted["environment"]["packages"]
    assert "OMP_NUM_THREADS" in persisted["environment"]["thread_controls"]


def test_timeout_is_preserved_as_a_failed_phase(tmp_path: Path) -> None:
    sleepy = tmp_path / "sleepy.py"
    sleepy.write_text(
        """
import time
def setup(params): return None
def run(state): time.sleep(1)
def validate(state, result): return {"ok": True}
""",
        encoding="utf-8",
    )
    config = make_config(tmp_path, sleepy, timeout=0.01)
    result = execute_phase(
        config,
        config.workloads[0],
        "test",
        tmp_path / "unused.prof",
    )
    assert result["ok"] is False
    assert result["timed_out"] is True


def test_git_metadata_captures_current_checkout() -> None:
    metadata, _ = git_metadata(Path(__file__).parents[1])
    assert metadata["available"] is True
    assert len(metadata["commit"]) == 40
