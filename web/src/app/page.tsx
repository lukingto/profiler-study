import {
  ArrowDownRight,
  CheckCircle2,
  FlaskConical,
  GitCommitHorizontal,
  Repeat2,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { bestResult, experiment, rows, type ExperimentRow } from "@/data/results";

function formatSpeedup(value: number) {
  return `${value.toFixed(4)}×`;
}

function runtimeReduction(row: ExperimentRow) {
  return ((row.baselineMs - row.profiledMs) / row.baselineMs) * 100;
}

function verdictBadge(verdict: ExperimentRow["verdict"]) {
  if (verdict === "clear-win") {
    return <Badge>Clear win</Badge>;
  }
  if (verdict === "small-win") {
    return <Badge variant="secondary">Small win</Badge>;
  }
  return <Badge variant="outline">Inconclusive</Badge>;
}

function ResultBars({ row }: { row: ExperimentRow }) {
  const values = [
    { label: "Baseline", value: row.baselineMs, tone: "bg-muted-foreground/35" },
    { label: "Unguided", value: row.unguidedMs, tone: "bg-neutral-500" },
    { label: "Profile-guided", value: row.profiledMs, tone: "bg-primary" },
  ];
  const max = Math.max(...values.map((item) => item.value));

  return (
    <div className="space-y-3" aria-label={`${row.workload} runtime comparison`}>
      {values.map((item) => (
        <div
          key={item.label}
          className="grid grid-cols-[6.75rem_1fr_4.75rem] items-center gap-3"
        >
          <span className="text-xs font-medium text-muted-foreground">{item.label}</span>
          <div className="h-2 overflow-hidden bg-muted">
            <div
              className={`h-full ${item.tone}`}
              style={{ width: `${(item.value / max) * 100}%` }}
            />
          </div>
          <span className="text-right font-mono text-xs tabular-nums">
            {item.value.toFixed(3)} ms
          </span>
        </div>
      ))}
    </div>
  );
}

export default function Home() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 border-b bg-card/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
          <div className="flex items-center gap-3">
            <div className="flex size-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <FlaskConical className="size-5" aria-hidden="true" />
            </div>
            <div>
              <p className="text-sm font-semibold leading-none">PerfAgent Study</p>
              <p className="mt-1 hidden text-xs text-muted-foreground sm:block">
                Profiler-guided optimization
              </p>
            </div>
          </div>
          <nav className="flex items-center gap-3 font-heading text-xs font-bold sm:gap-6 sm:text-sm">
            <a className="hover:text-primary" href="#results">
              Results
            </a>
            <a className="hover:text-primary" href="#findings">
              Findings
            </a>
            <a className="hover:text-primary" href="#method">
              Method
            </a>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-10 sm:px-8 sm:py-14">
        <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <article className="min-w-0 space-y-12">
        <section>
          <div>
            <Badge variant="secondary" className="mb-5">
              Preliminary study
            </Badge>
            <h1 className="max-w-4xl font-heading text-[32px] leading-tight font-bold tracking-tight lg:whitespace-nowrap">
              Can profiling improve agent optimization?
            </h1>
            <p className="mt-5 max-w-[65ch] text-base leading-[1.6] text-muted-foreground">
              We compared source-only and profiler-guided optimization on three
              scikit-learn workloads.
            </p>
          </div>
          <div className="mt-6 max-w-[65ch] border-l-4 border-black pl-4">
            <p className="text-base leading-[1.6]">
              <mark className="bg-black px-1.5 py-0.5 text-white">
                Profiling helped when it exposed redundant array passes.
              </mark>{" "}
              Gains stayed small when native code dominated.
            </p>
          </div>
        </section>

        <section className="grid gap-4" aria-label="Key metrics">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Best speedup</CardDescription>
              <CardTitle className="text-3xl tabular-nums">
                {formatSpeedup(bestResult.profiledSpeedup)}
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              {bestResult.workload}, iteration {bestResult.profiledIteration}
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Runtime reduction</CardDescription>
              <CardTitle className="flex items-center gap-2 text-3xl tabular-nums">
                {runtimeReduction(bestResult).toFixed(2)}%
                <ArrowDownRight className="size-5 text-primary" aria-hidden="true" />
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              Compared with baseline
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Experiment matrix</CardDescription>
              <CardTitle className="text-3xl">3 × 3</CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              Workloads × independent process runs
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Correctness</CardDescription>
              <CardTitle className="flex items-center gap-2 text-3xl">
                Passed
                <CheckCircle2 className="size-5 text-primary" aria-hidden="true" />
              </CardTitle>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground">
              Workload and upstream tests
            </CardContent>
          </Card>
        </section>

        <section id="results" className="scroll-mt-24 space-y-6">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-sm font-medium text-primary">Measured outcomes</p>
              <h2 className="mt-1 text-2xl font-semibold tracking-tight">Runtime by workload</h2>
            </div>
            <p className="text-xs text-muted-foreground">
              Lower runtime is better · Speedup = baseline ÷ optimized
            </p>
          </div>

          <div className="grid gap-5">
            {rows.map((row) => (
              <Card key={row.workload} className="flex flex-col">
                <CardHeader>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <CardTitle>{row.workload}</CardTitle>
                      <CardDescription className="mt-1.5 leading-5">
                        {row.description}
                      </CardDescription>
                    </div>
                    {verdictBadge(row.verdict)}
                  </div>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col gap-6">
                  <ResultBars row={row} />
                  <Separator />
                  <div className="flex items-end justify-between">
                    <div>
                      <p className="text-xs text-muted-foreground">Profile-guided speedup</p>
                      <p className="mt-1 text-2xl font-semibold tabular-nums">
                        <mark className="bg-black px-1.5 text-white">
                          {formatSpeedup(row.profiledSpeedup)}
                        </mark>
                      </p>
                    </div>
                    <Badge variant="outline">Iteration {row.profiledIteration}</Badge>
                  </div>
                  <p className="max-w-[65ch] text-sm leading-[1.6] text-muted-foreground">
                    {row.finding}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        <section id="findings" className="grid scroll-mt-24 gap-6">
          <Card>
            <CardHeader>
              <div className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
                <Repeat2 className="size-5" aria-hidden="true" />
              </div>
              <CardTitle className="pt-2">Iteration worked</CardTitle>
              <CardDescription>Profile → Optimize → Test → Benchmark → Re-profile</CardDescription>
            </CardHeader>
            <CardContent className="text-sm leading-6 text-muted-foreground">
              <p>
                Re-profiling StandardScaler exposed a second redundant array scan. Removing it
                raised speedup from 1.2065× to{" "}
                <mark className="bg-black px-1 text-white">1.4094×</mark>.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Profiling has limits</CardTitle>
              <CardDescription>Native work remained dominant</CardDescription>
            </CardHeader>
            <CardContent className="text-sm leading-6 text-muted-foreground">
              <p>
                Pairwise and histogram boosting spent most time in matrix operations, split
                search, and compiled kernels. They need native or sampling profilers.
              </p>
            </CardContent>
          </Card>
        </section>

        <section id="method" className="scroll-mt-24 rounded-xl border bg-card p-6 sm:p-8">
          <div className="grid gap-7">
            <div>
              <p className="text-sm font-medium text-primary">Methodology</p>
              <h2 className="mt-1 text-2xl font-semibold tracking-tight">
                Same setup, fair comparison
              </h2>
              <p className="mt-3 text-sm leading-6 text-muted-foreground">
                Every condition used the same commit, inputs, agent model, tests, and thread
                settings.
              </p>
            </div>
            <dl className="grid gap-4">
              <div className="rounded-lg bg-muted p-4">
                <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Aggregation
                </dt>
                <dd className="mt-2 text-sm leading-6">Median of 3 independent runs</dd>
              </div>
              <div className="rounded-lg bg-muted p-4">
                <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Runtime
                </dt>
                <dd className="mt-2 text-sm leading-6">{experiment.runtime}</dd>
              </div>
              <div className="rounded-lg bg-muted p-4">
                <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Thread control
                </dt>
                <dd className="mt-2 text-sm leading-6">{experiment.threadControl}</dd>
              </div>
              <div className="rounded-lg bg-muted p-4">
                <dt className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  <GitCommitHorizontal className="size-3.5" aria-hidden="true" />
                  Target commit
                </dt>
                <dd className="mt-2 truncate font-mono text-sm" title={experiment.commit}>
                  {experiment.commit.slice(0, 12)}
                </dd>
              </div>
            </dl>
          </div>
        </section>

        <section className="space-y-5">
          <div>
            <p className="text-sm font-medium text-primary">Next steps</p>
            <h2 className="mt-1 text-2xl font-semibold tracking-tight">Strengthen the evidence</h2>
          </div>
          <div className="grid gap-3">
            {[
              "Randomize run order and add confidence intervals.",
              "Test sparse, float32, NaN, weighted, and multiclass inputs.",
              "Repeat each condition with fresh agent attempts.",
            ].map((item, index) => (
              <div key={item} className="rounded-lg border bg-card p-4">
                <span className="font-mono text-xs text-primary">0{index + 1}</span>
                <p className="mt-3 text-sm leading-6 text-muted-foreground">{item}</p>
              </div>
            ))}
          </div>
        </section>
          </article>

          <aside className="z-10 space-y-5 lg:sticky lg:top-24">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Study snapshot</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex justify-between gap-4">
                  <span className="text-muted-foreground">Library</span>
                  <span className="font-mono">sklearn {experiment.version}</span>
                </div>
                <Separator />
                <div className="flex justify-between gap-4">
                  <span className="text-muted-foreground">Workloads</span>
                  <span>3</span>
                </div>
                <Separator />
                <div className="flex justify-between gap-4">
                  <span className="text-muted-foreground">Runs / condition</span>
                  <span>3</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Popular tags</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {["Profiling", "Coding agents", "scikit-learn", "Benchmark", "cProfile"].map(
                  (tag) => (
                    <Badge key={tag} variant="secondary">
                      {tag}
                    </Badge>
                  ),
                )}
              </CardContent>
            </Card>

            <div className="border border-dashed border-muted-foreground/40 bg-card p-5">
              <p className="font-heading text-[10px] font-bold tracking-[0.2em] text-muted-foreground">
                AD SPACE
              </p>
              <p className="mt-3 font-heading text-lg font-bold">Research tools</p>
              <p className="mt-2 text-sm leading-[1.6] text-muted-foreground">
                Reserved for profiling tools, datasets, or sponsor content.
              </p>
            </div>
          </aside>
        </div>
      </main>

      <footer className="border-t bg-card">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-5 py-6 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <span>Preliminary results · Not a general claim about all coding agents</span>
          <span className="font-mono">scikit-learn {experiment.version}</span>
        </div>
      </footer>
    </div>
  );
}
