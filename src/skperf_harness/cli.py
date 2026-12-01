"""Command-line interface for the experiment harness."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .runner import run_experiment


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skperf",
        description="Run reproducible profiler-guided optimization experiments.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("experiments/scikit-learn.toml"),
        help="experiment TOML manifest",
    )
    parser.add_argument(
        "--target-checkout",
        type=Path,
        help="override the target checkout from the manifest",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list configured workloads")

    run = subparsers.add_parser("run", help="execute a workload")
    run.add_argument("workload", help="configured workload name")
    run.add_argument(
        "--variant",
        required=True,
        help="comparison group, such as baseline or agent-profiled",
    )
    run.add_argument("--iteration", type=int, default=0)
    run.add_argument("--prompt-file", type=Path, help="copy the agent prompt into the run")
    run.add_argument("--notes-file", type=Path, help="copy manual observations into the run")
    run.add_argument(
        "--phase",
        choices=("test", "benchmark", "profile", "all"),
        default="all",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config, target_override=args.target_checkout)
        if args.command == "list":
            print(
                json.dumps(
                    {
                        "experiment": config.name,
                        "target_checkout": str(config.target_checkout),
                        "results_dir": str(config.results_dir),
                        "workloads": [
                            {
                                "name": workload.name,
                                "path": str(workload.path),
                                "params": workload.params,
                            }
                            for workload in config.workloads
                        ],
                    },
                    indent=2,
                )
            )
            return 0

        workload = config.workload(args.workload)
        record_path, record = run_experiment(
            config,
            workload,
            variant=args.variant,
            iteration=args.iteration,
            phase=args.phase,
            prompt_file=args.prompt_file,
            notes_file=args.notes_file,
        )
        print(
            json.dumps(
                {
                    "ok": record["ok"],
                    "result": str(record_path),
                    "phases_completed": [item["phase"] for item in record["phases"]],
                },
                indent=2,
            )
        )
        return 0 if record["ok"] else 1
    except (ConfigError, OSError, ValueError) as error:
        parser.error(str(error))
        return 2


if __name__ == "__main__":
    sys.exit(main())
