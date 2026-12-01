# Optimization patches

These mbox files preserve the scikit-learn changes produced in the controlled
experiment. Apply one condition to a clean scikit-learn 1.9.1 checkout at
`866c0f51e7560ef0303cbcc5f159df5382ea9e3f` with:

```bash
git am /path/to/<patch-file>.patch
```

Each file contains only the commits for one workload and condition. Profiled
iteration-2 files include both iteration commits in order.
