# Data provenance and licenses

The MIT license applies to original project code, not automatically to external content. The release separates acquired evidence, generated experiments and inherited calibration.

| Material | Coverage and role | Source / terms |
|---|---|---|
| Eo–Lie model calibration | Structural coefficients and shock processes | Eo and Lie (2020), credited in papers and source manifests. Source-paper PDFs are not redistributed in the release. |
| BGR equations and benchmark | Hybrid expectations and Table D1 verification | Brassil, Gibbs and Ryan (2025), RBA RDP 2025-02; citation and acquisition records retained. Source-paper PDFs excluded from release. |
| FOMC statement corpus | 220 retained statements, 2000–2025; 207 scheduled meetings | Federal Reserve public releases; URLs and raw-text provenance under `data/communication/fomc_statements/`. |
| Broad historical discovery | 326 usable records across four communication channels, 1979–2025 | Derek Harmon, Monetary Policy Transmission Database—Layer 1 Corpus, version 1, July 18, 2026, DOI 10.5281/zenodo.21429749, CC BY 4.0. Attribution and original README retained. |
| Full primary reports | First report each year, 47 reports, 1979–2025; 45 scored in focused confirmation | Federal Reserve/FRASER sources; `primary_reports.jsonl`, `primary_report_audit.json` and hashes. Curated public-source text replaces partial/misdated discovery records. |
| Framework corrections | Six linked, historically dated framework PDFs | Federal Reserve; `framework_repairs.json`. The 2025 file is date-specific, avoiding later revisions of the current-document URL. |
| Market shocks | Jarociński–Karadi update; matched analysis uses unique scheduled announcements | `github.com/marekjarocinski/jkshocks_update_fed`; data CC BY 4.0, code BSD-3; acquisition records under `data/communication/sources/jk_shocks/`. |
| Synthetic policy messages and answers | Development and confirmation rule settings | Project-generated, with exact symbolic reference answers; no human participant data. |
| LLM outputs | Saved classification and interpretation responses | Provider/model identifiers, parameters, request hashes and evidence retained. Outputs are experimental measurements, not human responses. No keys are included. |
| Survey expectations | University of Michigan median one-year expected inflation (FRED series MICH) and the Survey of Professional Forecasters median CPI forecasts, used to test the rule-of-thumb forecaster | FRED and the Federal Reserve Bank of Philadelphia, public; URLs, dates and hashes in `data/communication/surveys/manifest.json`. Raw survey files are excluded. See REPRODUCING.md for the CSV export procedure. |
| Legacy FRED observations | Inherited historical baseline diagnostics | CPIAUCSL and FEDFUNDS source manifests under `data/eolie_validation/`. They supply the held-out forecast test and the inflation series for the survey test; they are not used to estimate belief weights. |

The survey comparison tests the learning rule. Published evidence motivates scenario ranges. The release does not contain private household microdata, licensed news archives, emails, or course-submission feedback. The inventory in `docs/communication/DATA_INVENTORY.md` also records sources considered but not used; its availability notes are not claims that those datasets were analyzed.

Source corrections and rejected measures are documented in `HISTORY_FINDINGS.md`. Eleven initial broad provider responses are incomplete and remain missing. The focused report test retains the two corresponding report omissions. Strict quotation-match failures are preserved separately from classifications and checked against the primary passages where reported.
