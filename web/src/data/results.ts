export type ExperimentRow = {
  workload: string;
  shortName: string;
  description: string;
  baselineMs: number;
  unguidedMs: number;
  unguidedSpeedup: number;
  profiledMs: number;
  profiledSpeedup: number;
  profiledIteration: number;
  verdict: "clear-win" | "small-win" | "inconclusive";
  finding: string;
};

export const experiment = {
  project: "scikit-learn",
  version: "1.9.1",
  commit: "866c0f51e7560ef0303cbcc5f159df5382ea9e3f",
  aggregation: "Median of three independent per-process benchmark medians",
  runtime: "Python 3.12.3 · NumPy 2.5.5 · SciPy 1.18.1",
  threadControl: "All numerical libraries fixed to one thread",
};

export const rows: ExperimentRow[] = [
  {
    workload: "Pairwise distances",
    shortName: "Pairwise",
    description: "Dense float64 Euclidean distance matrix",
    baselineMs: 4.434,
    unguidedMs: 4.473,
    unguidedSpeedup: 0.9913,
    profiledMs: 4.357,
    profiledSpeedup: 1.0177,
    profiledIteration: 1,
    verdict: "inconclusive",
    finding:
      "Both agents chose the same optimization. Native matrix work dominated the remaining time.",
  },
  {
    workload: "StandardScaler",
    shortName: "Scaler",
    description: "Dense float64 fit and transform on 80,000 × 48 data",
    baselineMs: 26.193,
    unguidedMs: 21.81,
    unguidedSpeedup: 1.201,
    profiledMs: 18.584,
    profiledSpeedup: 1.4094,
    profiledIteration: 2,
    verdict: "clear-win",
    finding:
      "Profiling exposed two redundant full-array passes. Removing both cut runtime by 29.05%.",
  },
  {
    workload: "HistGradientBoosting",
    shortName: "HGB",
    description: "Binary classifier training with 30,000 samples",
    baselineMs: 488.69,
    unguidedMs: 486.614,
    unguidedSpeedup: 1.0043,
    profiledMs: 483.231,
    profiledSpeedup: 1.0113,
    profiledIteration: 2,
    verdict: "small-win",
    finding:
      "Less Python bookkeeping helped slightly, but compiled split search still dominated.",
  },
];

export const bestResult = rows.reduce((best, row) =>
  row.profiledSpeedup > best.profiledSpeedup ? row : best,
);
