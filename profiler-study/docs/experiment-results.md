# Preliminary experiment results

## Scope

These results were collected against scikit-learn 1.9.1 at commit
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f` with Python 3.12.3, NumPy
2.5.5, SciPy 1.18.1, and one thread for OpenMP, OpenBLAS, MKL, and BLIS.
Every reported value is the median of the per-process medians from three
independent harness runs. Every run passed its workload invariant, and the
corresponding upstream scikit-learn test file or directory passed after each
code change.

The study used one agent attempt per workload and condition. Results are
therefore preliminary rather than a statistical claim about agents in
general.

## Results

| Workload | Condition | Median | Speedup vs baseline | Runtime reduction |
| --- | --- | ---: | ---: | ---: |
| Pairwise distances | Baseline | 4.434 ms | 1.0000x | — |
| Pairwise distances | Unguided iteration 1 | 4.473 ms | 0.9913x | -0.88% |
| Pairwise distances | Profiled iteration 1 | 4.357 ms | 1.0177x | 1.74% |
| StandardScaler | Baseline | 26.193 ms | 1.0000x | — |
| StandardScaler | Unguided iteration 1 | 21.810 ms | 1.2010x | 16.73% |
| StandardScaler | Profiled iteration 1 | 21.710 ms | 1.2065x | 17.12% |
| StandardScaler | Profiled iteration 2 | 18.584 ms | 1.4094x | 29.05% |
| HistGradientBoosting | Baseline | 488.690 ms | 1.0000x | — |
| HistGradientBoosting | Unguided iteration 1 | 486.614 ms | 1.0043x | 0.42% |
| HistGradientBoosting | Profiled iteration 1 | 487.064 ms | 1.0033x | 0.33% |
| HistGradientBoosting | Profiled iteration 2 | 483.231 ms | 1.0113x | 1.12% |

Speedup is `baseline median / optimized median`. Negative runtime reduction
means a regression.

## Changes produced

### Pairwise distances

- Unguided commit `9e2a1ae` and profiled commit `cab7fa7` independently chose
  the same strategy: scale the newly allocated dense dot-product output in
  place to avoid an output-sized temporary.
- The profiled result was only 1.74% faster, while the unguided measurements
  regressed by 0.88%. At this workload duration, this difference is too small
  to separate confidently from measurement noise.
- Re-profiling still showed `safe_sparse_dot` and mandatory full-output
  elementwise operations as the main work. The iteration-2 agent stopped
  rather than introducing backend-specific behavior.

Classification: **optimization ceiling / native-code blind spot**. Profiling
made the remaining limit clearer, but did not reveal a materially different
first optimization.

### StandardScaler

- Both iteration-1 agents optimized `_incremental_mean_and_var` by avoiding
  redundant mask conversion/reduction for NaN-free input.
- The baseline profile attributed 33 ms across three calls to
  `ndarray.astype`. That row disappeared after iteration 1, and total profiled
  time fell from 114 ms to 85 ms.
- The profiler-guided second iteration reused already-required column sums to
  detect the common no-NaN case, avoiding another full input scan. Its median
  reached 18.584 ms, a 1.4094x speedup over baseline.

Classification: **clear profiler-guided iterative success**. Profiling exposed
an avoidable memory-bandwidth cost, and re-profiling identified a second
full-array pass that could be removed safely.

### HistGradientBoosting

- The unguided agent avoided copying gradient and Hessian arrays when building
  root histograms.
- Profiled iteration 1 removed repeated timing instrumentation when
  `verbose=0`; iteration 2 added `__slots__` to the frequently allocated
  `TreeNode`.
- Re-profiling reduced Python function calls from about 89,900 to 79,100, but
  most time remained in `split_next`, split computation, and binning.
- The final 1.12% runtime reduction is small and needs more repetitions before
  it can be considered a robust improvement.

Classification: **limited success / Python overhead is not the dominant
bottleneck**. The profile guided plausible changes, but the measured workload
is largely algorithmic and native numerical work.

## Preliminary answer to the research question

Profiling information did not automatically outperform source-only reasoning
on every workload. For pairwise distances, guided and unguided agents selected
the same optimization, and the remaining work was mostly native computation.
For histogram gradient boosting, profiler-guided reductions in Python
overhead produced only a small end-to-end effect.

The strongest result was StandardScaler. The profile exposed concrete
full-array memory operations, and a second profile-guided iteration increased
the speedup from 1.2065x to 1.4094x. This supports the narrower conclusion that
profiling is most useful when it reveals removable Python/NumPy passes over
large arrays and when updated profiles are used iteratively.

## Validity limitations and next measurements

- Run variants in randomized or interleaved order to reduce temporal drift.
- Increase independent process runs for the sub-2% pairwise and boosting
  changes and report confidence intervals.
- Repeat with additional input sizes, float32 data, sparse data, NaNs, sample
  weights, multiclass targets, and categorical features.
- Use a sampling or native profiler for workloads dominated by BLAS, Cython,
  or OpenMP work.
- Repeat each condition with multiple fresh agent attempts before making a
  general claim about guided versus unguided agents.

Raw JSON, profiles, prompts, diffs, environment metadata, and validation
records are stored under `results/scikit-learn-profiler-guidance/` in the
experiment workspace.
