# Experimental methodology

## Research question

Does runtime profiling information improve a coding agent's ability to optimize
real-world scikit-learn workloads, and for which bottlenecks does it help or fail?

The independent variable is the information supplied to the coding agent. The primary
dependent variable is median wall-clock time, subject to correctness. Secondary
observations include speedup, changed code, strategy, profiler hotspot movement, and
failure mode.

## Comparison groups

Use the same agent model, system instructions, target commit, workload, machine, and
measurement settings for both groups.

1. **Baseline** (`baseline`): unchanged target checkout.
2. **Unguided agent** (`agent-unguided`): provide the repository, workload source,
   correctness-test commands, and optimization goal, but no profiler output.
3. **Profiler-guided agent** (`agent-profiled`): provide the same material plus
   `profile.txt`, with the hotspot rows and call context left intact.

Do not let an agent see another group's change or result. Begin each agent group from
the same baseline commit in a separate Git worktree or fresh branch. Record the entire
prompt with `--prompt-file`.

## Preparation

1. Pin a scikit-learn commit and record compiler, BLAS/OpenMP implementation, CPU
   allocation, Python version, and environment variables that control thread counts.
2. Build the target once. Avoid rebuilding between timing repeats unless source changes
   require it.
3. Close unrelated CPU-intensive work. Keep power and CPU-allocation conditions stable.
4. Run the smoke experiment and confirm that `result.json`, `profile.prof`, and
   `profile.txt` are created.
5. Review workload sizes in `experiments/scikit-learn.toml`. Fix them before collecting
   baseline data; do not tune sizes separately for different groups.

Suggested environment controls:

```bash
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export BLIS_NUM_THREADS=1
```

The pairwise workload also explicitly requests one job. Record any departure from these
controls.

## Correctness protocol

The harness `test` phase checks a deterministic, workload-specific invariant before
timing. It is a fast guard, not a replacement for scikit-learn's test suite. Run the
corresponding upstream tests after every code change:

```bash
# pairwise-distances
python -m pytest sklearn/metrics/tests/test_pairwise.py

# standard-scaler
python -m pytest sklearn/preprocessing/tests/test_data.py

# hist-gradient-boosting
python -m pytest sklearn/ensemble/_hist_gradient_boosting/tests
```

Save the command, exit code, and output in an observation file and attach it with
`--notes-file`. If a change touches shared utilities, compiled kernels, or public API
behavior, run the broader relevant suite. Reject any result with failed upstream tests,
a failed workload invariant, a timeout, or an unexplained warning.

## Measurement protocol

For every workload and variant:

1. Reset to the assigned branch/worktree and verify the expected commit and diff.
2. Run `--phase all`. Setup and input generation occur outside the timed region.
3. Inspect `result.json`; require `"ok": true`.
4. Repeat complete invocations at least three times when making final claims. Individual
   invocations already contain warmups and repeated timed calls, but separate invocations
   expose process-level variability.
5. Compare medians first. Report all raw durations and dispersion; do not select only
   the fastest invocation.
6. Compute speedup as `baseline median / optimized median`. A value above 1 is faster.
7. Treat changes within normal run-to-run noise as inconclusive. Increase repeats or
   workload size uniformly if needed.

The runner captures the target commit, dirty state, porcelain status, and binary diff.
Commit or stash unrelated changes before measurement so `target.diff` represents only
the optimization under evaluation.

## Profiler-guided iteration

For the guided group, use this loop:

```text
Profile -> Optimize -> Test -> Benchmark -> Re-profile
```

Iteration 0 is the unchanged baseline profile. For iteration N:

1. Give the agent the current workload, relevant source and tests, previous prompt, and
   the latest cumulative profile summary.
2. Ask for one justified optimization aimed at a measured hotspot.
3. Run the workload invariant and upstream tests.
4. Benchmark with `--variant agent-profiled --iteration N`.
5. Re-profile the accepted code. Note whether the original hotspot shrank, moved, or
   remained unchanged.
6. Keep a change only if correctness holds and the performance result is repeatable.

Stop when the profile no longer identifies an actionable repository-level hotspot,
improvements are within noise, or further changes would compromise maintainability or
scope. Do not count reverted or incorrect changes as speedups; record them as failure
cases.

## Prompt controls

Unguided and guided prompts should use identical wording except for the profiler
section. Both should state:

- exact target commit and allowed files;
- workload command and parameters;
- correctness-test commands;
- requirement to preserve public behavior;
- prohibition on changing benchmark inputs or validation;
- requirement to explain the optimization.

The guided prompt additionally embeds or attaches `profile.txt` and clearly states
whether percentages are cumulative or internal time. Do not paraphrase only the single
top function: call context is part of the treatment being evaluated.

## Analysis and failure taxonomy

Evaluate each accepted attempt on:

- workload and upstream-test correctness;
- median speedup and variability;
- code size and optimization strategy;
- changed hotspot distribution after re-profiling;
- generality beyond the benchmark input.

Classify unsuccessful attempts rather than discarding them:

- **Profiler blind spot:** time is in native code, parallel work, allocation, or I/O that
  `cProfile` cannot attribute usefully.
- **Wrong level:** the hotspot is visible but not editable in scikit-learn, or the
  apparent Python caller merely dispatches expensive native work.
- **Agent misinterpretation:** cumulative time is mistaken for self time, or call context
  is ignored.
- **Benchmark overfitting:** the change exploits fixed dimensions, seed, or validation.
- **Correctness regression:** invariants or upstream tests fail.
- **Noisy/inconclusive:** measured change does not exceed run-to-run variation.
- **Optimization ceiling:** the remaining path is already dominated by optimized native
  code or unavoidable algorithmic work.

`cProfile` is intentionally the first, portable feedback source. If many failures are
profiler blind spots, that is an experimental finding and a reason to add a native or
sampling profiler in a later study—not to silently change the treatment midway.

## Threats to validity

- Three workloads do not represent all scikit-learn algorithms or sparse/dataframe
  inputs.
- A fixed model and prompt style may not generalize to other agents.
- `cProfile` adds instrumentation overhead and has limited native-code visibility.
- Machine load, thermal behavior, and linked numerical libraries can affect timings.
- Workload invariants are narrower than the full behavioral contract.

Keep raw records, prompts, diffs, and failed attempts so these limitations can be
audited.
