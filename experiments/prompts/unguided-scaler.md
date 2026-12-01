# Unguided agent prompt: StandardScaler

You are conducting the UNGUIDED arm of a controlled performance experiment on
scikit-learn 1.9.1 at commit
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f`.

Optimize the general implementation exercised by
`workloads/standard_scaler.py`: dense float64
`StandardScaler(copy=True).fit_transform` on 80000x48 input. The baseline
median is approximately 26.19 ms.

Do not use profiling tools or profile output. Do not modify the workload,
validation, or public behavior, and do not special-case the fixed dimensions
or seed. Make at most one focused, maintainable repository-level optimization.
Preserve dtype, sparse, sample-weight, NaN, and array API semantics. Add or
adjust a focused upstream test if warranted, and explain the optimization.
