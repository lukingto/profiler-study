# skperf-harness

`skperf-harness` is a small, dependency-free Python CLI for studying whether
profiler feedback helps coding agents optimize scikit-learn. It runs deterministic
correctness checks, benchmarks, and `cProfile` captures in isolated subprocesses and
writes an append-only JSON record for every attempt.

The harness deliberately does not invoke an agent or generate a report. Prompts, code
changes, upstream tests, and conclusions remain visible experimental inputs rather than
being hidden in an orchestration framework.

## Included workloads

| Workload | scikit-learn area | Timed operation |
| --- | --- | --- |
| `pairwise-distances` | `sklearn.metrics` | Dense Euclidean distance matrix |
| `standard-scaler` | `sklearn.preprocessing` | `StandardScaler.fit_transform` |
| `hist-gradient-boosting` | `sklearn.ensemble` | Classifier fit and probability prediction |

Each workload has a fixed random seed and validates shape, finiteness, and
workload-specific numerical invariants. `workloads/smoke.py` tests the harness without
scikit-learn.

## Setup

Use Python 3.11 or newer. Clone scikit-learn beside this repository so the default
manifest resolves it, then install both projects:

```bash
git clone https://github.com/scikit-learn/scikit-learn.git ../scikit-learn
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pip install -e ../scikit-learn
```

If the checkout is elsewhere, pass `--target-checkout /path/to/scikit-learn` before
the subcommand. The target path is added to `PYTHONPATH`, and each worker runs with
that checkout as its current directory.

## Usage

Verify the harness first:

```bash
skperf --config experiments/smoke.toml list
skperf --config experiments/smoke.toml run smoke \
  --variant baseline --iteration 0 --phase all
```

Run a scikit-learn baseline:

```bash
skperf --config experiments/scikit-learn.toml list
skperf --config experiments/scikit-learn.toml run pairwise-distances \
  --variant baseline --iteration 0 --phase all
```

`--phase` accepts `test`, `benchmark`, `profile`, or `all`. An `all` run stops after
the first failure, so a failed correctness check cannot produce a valid benchmark.
The process returns a nonzero exit code for failed or timed-out runs.

Preserve the exact agent prompt and free-form observations with the measurement:

```bash
skperf --config experiments/scikit-learn.toml run pairwise-distances \
  --variant agent-profiled --iteration 1 --phase all \
  --prompt-file prompts/profiled-iteration-1.md \
  --notes-file observations/profiled-iteration-1.txt
```

## Result layout

Every invocation creates a unique directory:

```text
results/
  <experiment>/<variant>/iteration-000/<workload>/<timestamp-uuid>/
    result.json
    profile.prof       # profile/all runs
    profile.txt        # cumulative top 40
    target.diff        # when the target checkout has an unstaged/staged diff
    prompt.*           # when supplied
    notes.*            # when supplied
```

`result.json` includes raw durations, summary statistics, validation output, timeout
and subprocess diagnostics, Python/platform metadata, target commit and dirty state,
manifest parameters, and artifact names. Results are ignored by Git and are never
overwritten.

Open a binary profile for deeper inspection:

```bash
python -m pstats results/.../profile.prof
```

## Development

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

See [docs/methodology.md](docs/methodology.md) for the controlled comparison and
iteration protocol. The first completed run is summarized in
[docs/experiment-results.md](docs/experiment-results.md).
