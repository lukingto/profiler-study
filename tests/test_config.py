from pathlib import Path

import pytest

from skperf_harness.config import ConfigError, load_config


def write_manifest(tmp_path: Path, extra: str = "") -> Path:
    target = tmp_path / "target"
    target.mkdir()
    workload = tmp_path / "workload.py"
    workload.write_text("# test workload\n", encoding="utf-8")
    manifest = tmp_path / "experiment.toml"
    manifest.write_text(
        f"""
[experiment]
name = "unit"
target_checkout = "target"
results_dir = "output"

[defaults]
warmups = 0
repeats = 4
profile_repeats = 2
timeout_seconds = 5

[[workloads]]
name = "tiny"
path = "workload.py"
params = {{ size = 5 }}
{extra}
""",
        encoding="utf-8",
    )
    return manifest


def test_load_config_resolves_paths_and_defaults(tmp_path: Path) -> None:
    config = load_config(write_manifest(tmp_path))
    workload = config.workload("tiny")

    assert config.name == "unit"
    assert config.target_checkout == tmp_path / "target"
    assert config.results_dir == tmp_path / "output"
    assert workload.path == tmp_path / "workload.py"
    assert workload.warmups == 0
    assert workload.repeats == 4
    assert workload.params == {"size": 5}


def test_target_override_takes_precedence(tmp_path: Path) -> None:
    alternate = tmp_path / "alternate"
    alternate.mkdir()
    config = load_config(write_manifest(tmp_path), target_override=alternate)
    assert config.target_checkout == alternate


def test_unknown_workload_has_helpful_error(tmp_path: Path) -> None:
    config = load_config(write_manifest(tmp_path))
    with pytest.raises(ConfigError, match="choose one of: tiny"):
        config.workload("missing")


def test_rejects_invalid_repeat_count(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="repeats must be >= 1"):
        load_config(write_manifest(tmp_path, "repeats = 0"))
