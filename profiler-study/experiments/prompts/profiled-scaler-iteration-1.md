# Profiler-guided agent prompt: StandardScaler, iteration 1

You are conducting the PROFILE-GUIDED arm of a controlled performance
experiment on scikit-learn 1.9.1 at commit
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f`.

Optimize the general implementation exercised by
`workloads/standard_scaler.py`: dense float64
`StandardScaler(copy=True).fit_transform` on 80000x48 input. The baseline
median is approximately 26.19 ms.

Do not modify the workload, validation, or public behavior, and do not
special-case the fixed dimensions or seed. Make at most one focused,
maintainable repository-level optimization. Preserve dtype, sparse,
sample-weight, NaN, and array API semantics. Add or adjust a focused upstream
test if warranted.

The following cProfile summary covers three workload calls (0.114 seconds
cumulative):

```text
ncalls  tottime  cumtime  function
3       0.000    0.114    standard_scaler.py:22(run)
3       0.000    0.114    base.py:913(fit_transform)
3       0.000    0.090    _data.py:903(fit)
3       0.000    0.089    _data.py:930(partial_fit)
3       0.021    0.085    extmath.py:1118(_incremental_mean_and_var)
27      0.036    0.036    numpy ufunc reduce
9       0.033    0.033    numpy.ndarray.astype
3       0.015    0.024    _data.py:1092(transform)
6       0.000    0.012    validation.py:733(check_array)
```

Use the profile as evidence, distinguish cumulative from self time, and
explain how the proposed change targets measured work.
