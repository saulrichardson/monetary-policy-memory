# Numerical pipeline performance and storage

The detailed profile below measures the original replication and fixed-smoothing pipeline. The extended fully tuned, robust, floor, and historical investigation has its own stage timings in `results/eolie_reproduction_manifest.json`; the original 19-second timing is not the runtime of the extended study.

The complete Eo--Lie numerical investigation, including all tables and four pairs of PNG/PDF figures, took **18.53 seconds** without profiling on the development machine. The finer robustness menu is the dominant workload. Its 10,962 candidate policies are evaluated in five structural scenarios, giving 54,810 equilibrium evaluations before the remaining experiments and optimization searches.

This measurement covers `eolie.run.run`: source reconstruction, all thirteen numerical checks, fixed-coefficient memory comparisons, response-coefficient searches, constrained tuning and boundary audits, both robustness menus, CSV/JSON output, and figure rendering. It excludes the separate empirical-validation pipeline, environment installation, and paper/document compilation.

## December 2 historical-floor validation runtime

The complete updated reproduction, including static/type checks, **63 tests**, API documentation and both papers, took **132.6 seconds** in the recorded run. Historical floor evaluation took 12.44 seconds; its independent forecast/score/activation audit took 2.01 seconds. The new evaluator shares origin-only filtered states across projection methods and records every declared comparison. It adds no dependency or parallel worker layer. Per-stage timings and hashes are in the reproduction manifest.

## Extended investigation runtime

The complete December 1 extension run took **137.7 seconds** before the supplemental independent robust audit (about one additional second), including figures, historical uncertainty, 43 tests, static/type checks, API documentation, and both papers. This is an observed single run on the same machine, not a general hardware benchmark. Individual wall times were:

| Stage | Seconds |
|---|---:|
| Original replication and fixed-smoothing study | 18.82 |
| Fixed-fit empirical evaluation | 8.84 |
| Joint tuning and objective frontier | 22.11 |
| Exact endpoint, mechanism, and shock mix | 5.07 |
| Robust menu and constrained refinements | 59.00 |
| Rate-floor episodes and horizon checks | 8.76 |
| Independent floor audit | 1.83 |
| Historical windows and error uncertainty | 5.27 |

The expanded robust menu is now the largest stage. Its compact NumPy archives retain full candidate-by-scenario losses and rate variances for independent selection checks; they total about 7.2 MB. CSV/JSON remain the human-readable summaries. The serial order preserves tuning-to-policy-to-floor dependencies. Independent candidate chunks are a possible future parallelization, but a roughly two-minute end-to-end run is practical without added scheduling complexity.

## Measured environment and method

Measurements were taken on December 1, 2026, using macOS 27.2.1 on ARM64, Python 3.13.11, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.1, and Matplotlib 3.11.2. `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` were set before Python started. The model-file SHA256 was `b26a85df8166a2c50b3e8b6d79f88150291b0d84528b14a02b3dcf441b93aaf6`.

One ordinary run and one `cProfile.Profile.runcall` run executed in separate temporary output directories within the same Python process. Both started after the core module imports; the second run benefited from libraries already imported and cached resources. Wall time used `time.perf_counter`; CPU time used `time.process_time`. These are observed single-run measurements, not a distribution of benchmark timings.

| Measurement | Ordinary run | Profiled run |
|---|---:|---:|
| Complete pipeline, wall seconds | 18.527 | 26.062 |
| Complete pipeline, process CPU seconds | 17.130 | 24.390 |
| Numerical stages before figures, wall seconds | 17.493 | 24.561 |
| Finer-menu stage, wall seconds | 11.311 | 16.613 |
| Numerical verification checks passed | 13 / 13 | 13 / 13 |
| CSV tables identical to frozen results | 18 / 18 | 18 / 18 |

Every generated numerical CSV matched the previously frozen table **byte for byte** in both runs. Profiling and the documentation/style cleanup therefore did not alter these scientific outputs. Timing metadata and PDF creation metadata are not suitable byte-equality comparisons.

Instrumentation increased observed wall time by about 40.7%; the ordinary run is the relevant estimate of user-facing runtime. The finer menu accounted for about 61.0% of ordinary pipeline wall time. Process CPU time was about 92.5% of wall time, consistent with a primarily computational workload rather than waiting on network or file access.

## Where time is spent

The profiler recorded 38,571,009 calls, including 38,393,063 primitive calls. The main selected cumulative-time entries are below. Cumulative times include nested calls and must **not** be summed across rows.

| Function or stage | Calls | Cumulative seconds |
|---|---:|---:|
| `eolie.model.solve` | 77,972 | 22.731 |
| Finer-menu `eolie.refinement.run` | 1 | 16.613 |
| SciPy discrete Lyapunov solver | 77,990 | 7.115 |
| SciPy ordered QZ decomposition | 77,972 | 6.714 |
| All SciPy `minimize` calls | 315 | 6.688 |
| Unconstrained `optimize_policy` calls | 50 | 3.951 |
| Constrained/coarse-menu `eolie.activity.run` | 1 | 3.207 |
| `constrained_optimum` | 15 | 2.787 |
| `eolie.model.matrices` | 77,972 | 0.848 |
| `eolie.model.moments` | 77,988 | 0.835 |

The core cost is repeated QZ solution and stationary covariance calculation, which the policy searches require. This is useful computation: every candidate has its own expectations equilibrium, rather than reusing the baseline transition matrix after changing policy. The 18 extra Lyapunov calls arise from independent shock-wise covariance checks. The profile gives little reason to optimize string formatting, table construction, or disk storage before the equilibrium solver workload.

The implementation already uses dense NumPy/SciPy linear algebra, analytical stationary covariances, and small policy-dependent state spaces. Stationary losses do not require long stochastic simulations. The 800-quarter impulse sums are confined to verification, where they provide an independent covariance calculation. No approximation or reduced search was introduced for these timing measurements.

## Concurrency decision

The shipped pipeline executes serially. A complete run under twenty seconds and a finer-menu stage of about eleven seconds do not justify a multiprocessing layer for this submission. The finite-menu evaluations are independent and could be parallelized if the scenario set or policy grid grows substantially. That potential speedup has not been benchmarked here.

If scaling becomes necessary, assign **chunks of policies or complete scenarios** to worker processes, return results in a fixed index order, and retain one BLAS thread per worker. Sending each tiny equilibrium solve as a separate process-pool job would add scheduling and serialization overhead; combining a process pool with unrestricted BLAS threads could oversubscribe the machine. The dependent optimizer iterations and result-writing stages should stay ordered. A parallel implementation would need equality checks for policy selections, feasibility, and losses before replacing the deterministic serial baseline.

## Storage choice

The frozen numerical artifacts are small:

| Format | Files | Combined size, bytes | Purpose |
|---|---:|---:|---|
| CSV | 18 | 681,454 | Flat numerical tables, diagnostics, and scenario paths |
| JSON | 5 | 26,500 | Nested summaries, assumptions, selections, and check metadata |
| PNG | 4 | 549,734 | Direct display and quick visual inspection |
| PDF | 4 | 88,495 | Vector figures for the paper |

Counts exclude the separate empirical-validation artifacts. CSV and JSON keep the complete numerical output below 0.71 MB, work with standard tools, and support direct inspection and reproducibility comparisons. A binary columnar format such as Parquet would add a dependency and reduce inspectability with little practical benefit at this scale. PNG and PDF serve different presentation needs; PDF preserves vector text and lines for publication.

The finer menu keeps its loss and rate-SD arrays in memory and saves the menu definition, counts, selected policies, and their scenario paths. Those two numerical arrays require 876,960 bytes in total (`10,962 × 5 × 2 × 8`). The coarse menu retains its full candidate-by-scenario table for inspection. The deterministic finer menu can be reconstructed from the code and calibration without a large binary cache. A future substantially larger search could save chunked Parquet tables or compressed NumPy arrays with explicit schema and parameter metadata.

## Reproduce the profile without overwriting research results

From the project root, run the following after installing the locked environment. Temporary numerical tables and figures are removed automatically; the profile summary is printed to the terminal. Core imports occur before profiling, matching the scope above.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python - <<'PY'
import contextlib
import cProfile
import io
import pstats
import tempfile
import time
from pathlib import Path
from eolie.run import run

with tempfile.TemporaryDirectory(prefix="eolie-profile-") as directory:
    profile = cProfile.Profile()
    wall_start = time.perf_counter()
    cpu_start = time.process_time()
    with contextlib.redirect_stdout(io.StringIO()):
        result = profile.runcall(run, Path(directory))
    print(f"Wall seconds: {time.perf_counter() - wall_start:.3f}")
    print(f"CPU seconds: {time.process_time() - cpu_start:.3f}")
    print(f"Numerical checks passed: {result['verification']['passed']}")
    pstats.Stats(profile).strip_dirs().sort_stats("cumulative").print_stats(25)
PY
```

For an ordinary timing, replace `profile.runcall(run, Path(directory))` with `run(Path(directory))` and omit the final `pstats` line. Timing varies with the machine and concurrent workload; correctness is checked by the numerical identities and frozen output comparisons, not by reaching a particular runtime.

## December 2 memory-design revision

The full frozen-input pipeline, including original checks, free-memory optimization,
empirical mixture fitting, all three shadow-inheritance comparisons, 105 tests,
lint/types, API documentation, and both papers, completed in 208.35 seconds
in the recorded local run. This is a measured environment-specific runtime,
not a general performance guarantee. Per-stage timings and input hashes are in
`results/eolie_reproduction_manifest.json`; the retained log is
`deliverables/reproduction_memory_revision.log`.

## December 3 credibility and objective revision

The complete 34-stage frozen-input pipeline finished in **412.75 seconds** in
the recorded local run, including 158 passing tests, all independent audits,
Ruff and type checks, API documentation, and both manuscripts. New credibility
computation took 11.83 seconds, objective retuning 174.20 seconds, and forecast
diagnosis 2.21 seconds. Their separate independent audits took 0.74, 0.62, and
8.48 seconds respectively. The objective stage retunes three policy families
at twenty weight settings and profiles every rolling window, so it is useful
model-solving work rather than report overhead. These are environment-specific
measurements, not general timing guarantees. The current manifest and
`deliverables/reproduction_credibility_revision.log` retain the complete record.
