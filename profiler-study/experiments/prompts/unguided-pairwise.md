# Unguided agent prompt: pairwise distances

You are conducting the UNGUIDED arm of a controlled performance experiment on
scikit-learn 1.9.1 at commit
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f`.

Optimize the general implementation exercised by
`workloads/pairwise_distances.py`: dense float64 Euclidean
`pairwise_distances`, with X shape 1200x64, Y shape 900x64, and `n_jobs=1`.
The baseline median is approximately 4.43 ms.

Do not use profiling tools or profile output. Do not modify the workload,
validation, or public behavior, and do not special-case the fixed dimensions
or seed. Make at most one focused, maintainable repository-level optimization.
Preserve array API and sparse semantics. Add or adjust a focused upstream test
if warranted, and explain the optimization.
