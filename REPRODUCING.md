# Reproducing the final investigation

## Default: no API keys and no network after installation

```sh
uv sync --locked
uv run --locked python scripts/reproduce.py
```

The entry point tests source code, re-solves the 403 retained feasible policies, replays every retained controlled interpretation and historical-label experiment, recalculates the market checks, generates publication graphics, builds API documentation and builds the API documentation. It fails on a failed stage and records timings and input hashes in `results/communication/release/reproduction_manifest.json`. `COMMUNICATION_OFFLINE=1` is set for all child processes. Missing cached responses cause failure rather than an API request.

This is verification/reproduction from retained search outputs, not a claim that every optimization was repeated. All central losses and moments are recalculated from the saved coefficients. Multistart optimization and the floor search are separate, more expensive steps.

## Survey data and paper tables

The default release includes aggregate survey scores. For a raw rerun, save the two series under `data/communication/surveys/`. See the [manifest](data/communication/surveys/manifest.json) for original download URLs, dates and hashes.

1. Download [Michigan one-year expectations](https://fred.stlouisfed.org/graph/fredgraph.csv?id=MICH) as `MICH.csv` with columns observation_date and MICH. Source and copyright © Surveys of Consumers, University of Michigan, retrieved from FRED, Federal Reserve Bank of St. Louis.
2. Download the [Philadelphia Fed median CPI workbook](https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/survey-of-professional-forecasters/data-files/files/median_cpi_level.xlsx). Export the first sheet as `spf_median_cpi_level.csv`, retaining YEAR, QUARTER and CPI3 through CPI6. Preserve missing entries as blanks or #N/A.
3. Run `uv run --locked python scripts/reproduce.py --surveys`. The 75-quarter comparison ends in 2026Q3. Use the original vintage for exact results. Revisions can change scores and a CSV export can differ at the byte level.

Run `uv run --locked python scripts/build_paper.py` with a full TeX Live installation. The builder writes Tables 12 and 13 from the forecast and survey CSVs, then runs latexmk. The other tables and prose retain published values. The figures read from figures/communication. Use the tagged checkout to recover reference outputs after experiments.

## Rerun numerical searches

Use `uv run --locked python scripts/reproduce.py --full` to retune both belief grids and repeat the 600 structural draws. This is computationally expensive. The floor and credibility sweeps below are independent additional searches.


```sh
# Independently retune the 11 × 11 belief grids at both learning speeds.
uv run python scripts/reproduce.py --retune-belief-grid

# Other retained development and stress-test experiments:
uv run python -m communication_beliefs.experiments e1 e2
uv run python -m communication_beliefs.doubt
uv run python -m communication_beliefs.existence
uv run python -m communication_beliefs.credibility
uv run python -m communication_beliefs.bounds cap-check
uv run python -m communication_beliefs.bounds grid-check
uv run python -m communication_beliefs.regions
uv run python -m communication_beliefs.regions sweep
uv run python -m communication_beliefs.robustness
```

Run searches in a separate checkout if preserving the released coefficients exactly matters: they overwrite their result files. Infeasible and inconclusive outcomes are retained. Floor mixed-integer certificates concern the specified finite horizon and terminal continuation. Runtime is substantially longer than replay and can depend on numerical libraries and solver behavior.

## Regenerate only selected artifacts

```sh
uv run python scripts/audit_communication_release.py
uv run python scripts/reproduce_interpretation.py
COMMUNICATION_OFFLINE=1 uv run python scripts/reproduce_history.py
uv run python -m communication_beliefs.text_validation --skip-api
uv run python scripts/communication_range_sensitivity.py
uv run python scripts/build_paper.py
```

Historical raw PDFs/HTML are optional acquisition caches. Committed extracted text and hashes define the final analysis, including full-report and dated-framework corrections. `history_corpus`, `history_frameworks` and `history_primary_reports` provide reacquisition; changing a live source can invalidate old request hashes. Use offline replay for the released experiment.

## API use

The final release needs neither OpenAI nor OpenRouter credentials. Modules that create new classifications have explicit model specifications, cached request hashes and budget limits. Running them with offline mode disabled is a separate paid experiment. Never commit credentials. Cached synthetic-reader results do not imply that the model is representative of households.

