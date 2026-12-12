# Final claim-to-evidence map

| Claim | Authoritative output | Independent support / scope |
|---|---|---|
| Full-information current loss 11.2355; fading 9.3406; gain 16.9% | `results/communication/e6_belief_surface_gain0.08.csv`, row (1,1) | `scripts/audit_communication_release.py` re-solves saved policies; tests recover the full-information economy |
| Belief channels have different effects; absolute and relative gains differ | `results/communication/communication_paths.csv`; `e6_surface_summary_gain*.csv` | Independently retuned families at each point; a conditional change in weights, not an estimated communication treatment |
| Household/professional boundary sensitivity | `results/communication/audience_range_sensitivity.csv` | `scripts/communication_range_sensitivity.py`; equal grid weights, explicitly counted infeasible cells |
| Duration can reverse the fixed-gain ranking | `results/communication/interpretation/duration_robustness.csv`, `duration_breakevens.csv` | Full equilibrium re-solves; exact isolated rate-exposure identity in `EXPOSURE_DERIVATION.md`; separate known-rule economies |
| Extraction plus symbolic calculation succeeds on known rules | `results/communication/interpretation/*_extraction.csv`, `experiment_totals.json` | Exact-arithmetic reference answers, development/confirmation settings and missing-information controls |
| 55/96 unresolved comparisons when duration is omitted | `results/communication/interpretation/*_scores.csv` | Symbolic bounds over the entire specified duration interval; no model-generated gold labels |
| Historical numerical objectives differ across eras | `results/communication/history/primary_targets.csv`, `primary_target_consensus.csv` | Primary PDFs, source hashes and quotation audits; 45 scored years, two unscored; 2009 participants versus Committee distinction |
| Thresholds do not imply an automatic rate hike; make-up retains judgment | `results/communication/history/primary_case_checks.json` | Original 2013 and 2021 Fed transcript page references |
| Limited market association at guidance changes | `results/communication/text/v5_market.csv` | Exact timestamp join, documented date correction; direction check remains negative; observational association |
| Structural uncertainty: full-information gain 16.4% median, 8.4-20.7% (5-95%) over 300 draws | `results/communication/structural_uncertainty.csv`, `structural_uncertainty_summary.json` | `scripts/communication_structural_uncertainty.py`; shock sizes drawn from the estimate in `results/eolie_shock_mix_empirical.json`, declared ranges for calibrated parameters; seed recorded |
| Held-out forecasts 2008-2026 against persistence and the training mean | `results/communication/heldout_validation.csv` | `scripts/communication_heldout_validation.py` on the stored forecasts in `results/eolie_shock_mix_predictions.csv`; paired block-bootstrap intervals |
| Rule-of-thumb forecaster against household and professional surveys | `results/communication/survey_validation.csv`, `survey_weights.csv` | `scripts/communication_survey_validation.py`; no fitted parameters in the headline comparison; acquisition manifest in `data/communication/surveys/` |
| Responses to a markup shock under both rules | `results/communication/impulse_example.csv`, `figures/communication/impulse_responses.png` | `scripts/communication_impulse_example.py` checks the responses against stored volatilities |
| Understanding without belief in the path raises the loss | `results/communication/understanding_check.csv` | `scripts/communication_understanding_check.py`: fixed rule, rising understanding |
| Market association with a bootstrap interval | `results/communication/text/v5_market.csv` | `communication_beliefs.text_validation`; difference .022, 95% interval -.001 to .047 |
| Numerical verification | `results/communication/release/numerical_audit.json` | 274 tests plus 403 re-solved feasible policy choices |

## Contribution versus inheritance

Eo–Lie supplies the calibrated private economy and baseline memory rules. Brassil–Gibbs–Ryan supplies the long-horizon hybrid-expectations framework; its simpler target-criterion benchmark is separately reproduced. The project separates inflation/output forecast weight from rate-path belief, retunes both rule families under a common cap, examines credibility and floor cases, and links a known-answer policy-interpretation benchmark to a duration mechanism. The historical target transition is a descriptive replication of established institutional history. The failed broad novelty classifier is documented rather than promoted as a finding.

## Validation boundaries

Published numerical replication and equation residuals verify code. Synthetic tasks validate extraction against known reference answers. Historical source checks establish what a document says. Market associations are external consistency evidence. None separately or jointly estimates the causal effect of adopting the simulated rule or identifies population belief weights. The working paper's validation section states these different targets explicitly.
