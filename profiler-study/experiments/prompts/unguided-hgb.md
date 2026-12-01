# Unguided agent prompt: histogram gradient boosting

You are conducting the UNGUIDED arm of a controlled performance experiment on
scikit-learn 1.9.1 at commit
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f`.

Optimize the general implementation exercised by
`workloads/hist_gradient_boosting.py`: dense binary
`HistGradientBoostingClassifier` with 30000 samples, 40 features,
`max_iter=60`, and `early_stopping=False`. The baseline median is
approximately 488.69 ms.

Do not use profiling tools or profile output. Do not modify the workload,
validation, or public behavior, and do not special-case the fixed dimensions
or seed. Make at most one focused, maintainable repository-level optimization.
Preserve multiclass, missing-value, categorical, and sample-weight semantics.
Add or adjust a focused upstream test if warranted, and explain the
optimization.
