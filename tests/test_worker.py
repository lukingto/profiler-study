from pathlib import Path

import pytest

from skperf_harness.worker import WorkloadContractError, execute, load_workload, summarize


def test_summarize_reports_stable_statistics() -> None:
    summary = summarize([0.4, 0.1, 0.2, 0.3])
    assert summary["count"] == 4
    assert summary["median_seconds"] == pytest.approx(0.25)
    assert summary["mean_seconds"] == pytest.approx(0.25)
    assert summary["p95_seconds"] == pytest.approx(0.4)


def test_execute_smoke_all_phases(tmp_path: Path) -> None:
    workload = Path(__file__).parents[1] / "workloads" / "smoke.py"

    test_result = execute(workload, {"size": 100}, "test", 0, 1, 1, None)
    benchmark = execute(workload, {"size": 100}, "benchmark", 1, 3, 1, None)
    profile_path = tmp_path / "smoke.prof"
    profile = execute(workload, {"size": 100}, "profile", 0, 1, 2, profile_path)

    assert test_result["validation"]["ok"]
    assert benchmark["summary"]["count"] == 3
    assert profile["validation"]["ok"]
    assert profile_path.is_file()


def test_load_workload_rejects_missing_contract(tmp_path: Path) -> None:
    workload = tmp_path / "broken.py"
    workload.write_text("def setup(params): return params\n", encoding="utf-8")
    with pytest.raises(WorkloadContractError, match=r"run"):
        load_workload(workload)
