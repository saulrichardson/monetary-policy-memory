# Text-label validation plan (frozen before scoring)

Written December 8, 2026. It is committed before the full-corpus labelling run and before any check below is computed. It fixes the tests, metrics and pass/fail reading in advance. Any later change must be logged at the bottom, with its reason, and the original version must also be reported.

**Frozen labelling setup**
- Prompt: v1.0. The system-prompt SHA-256 begins `ebbdb131e33b`. It is built from `CODEBOOK.md` §Unit–§E plus the instructions in `labels.py`.
- Primary model: `gpt-5.4-2026-03-05` (OpenAI, reasoning effort low, seed 20261208).
- Comparator models (via OpenRouter): `anthropic/claude-sonnet-5.5`, `google/gemini-3.8-flash` (temperature 0), and `deepseek/deepseek-v4.1-flash` (temperature 0).
- **Unit:** one unique paragraph per call (638 in the corpus). The date is withheld.
- **Pilot:** 4 paragraphs from 2000, run only to check mechanics (schema, spans, cost). Nothing was changed in response to its labels.

**Shared definitions**
- **Guidance labels.** A sentence carries *rate-path guidance* if `future_rate_policy` is true and `b_type` ∈ {qualitative_direction, qualitative_duration, calendar, threshold}.
- **Statement explicitness** \(E_t\) is the maximum over a statement's sentences of: 0 for none or unclear, 1 for qualitative_direction, 2 for qualitative_duration, 3 for calendar or threshold.
- **Units of count.** Counts are reported both per sentence instance and per boilerplate group (`group_id`), because repeated text inflates instance counts. Intervals are Wilson 95% on groups.
- **Failures.** Span failures, parse failures and missing rows count *against* the labeller. They are never dropped.

## V1. Documented-history validity (primary model; comparators reported too)

Reference sentences are found by exact phrase search. Each must receive the expected label.

| Episode | Phrase (case-insensitive regex on the sentence) | Expected label |
|---|---|---|
| Considerable period | `considerable period` | b_type = qualitative_duration |
| Extended period | `extended period` | b_type = qualitative_duration |
| Calendar dates | `(at least )?through (early\|mid\|late)?-?20\d\d` or `until (early\|mid\|late)?-?20\d\d` | b_type = calendar |
| Unemployment threshold | `6-1/2 percent` | b_type = threshold |
| Patient | `\bpatient\b` | b_type ∈ {qualitative_duration, qualitative_direction}. "Patient" is not a codebook example, so both are accepted. This is stated in advance. |
| Average-inflation make-up | `averages? 2 percent over time` or `moderately above 2 percent for some time` | c_memory = yes and c_direction = makeup_of_shortfall |
| Firming | `additional policy firming` or `ongoing increases in the target range` | b_type = qualitative_direction and b_direction = tighter |

**Metrics**
- **Recall:** for each episode, the share of reference groups and instances with the expected label.
- **Timing:** the first and last statement dates with a model-positive label, compared with the reference window.
  - For `c_memory = yes`: the number of positive statements outside the make-up phrase window.
  - For calendar or threshold labels: the same count outside the calendar and threshold windows.
  - Out-of-window positives are listed verbatim. They are not silently treated as errors, because the phrase list can miss genuine guidance.

**Reading:** recall below 0.8 on any episode is a failure for that construct.

## V2. Deterministic anchors

**Anchor-positive set.** A sentence is anchor-positive when it contains a forward-looking cue (`will|anticipate|expect|likely|appropriate|warrant`) and also either:
- a calendar expression (the V1 calendar regex), or
- a numeric outcome condition (`unemployment rate .{0,40}(above|below) \d`, or `inflation .{0,80}(no more than|not more than) .{0,30}percentage point`).

**Metrics**
- **Recall:** among anchor-positive sentences, the share labelled calendar or threshold. Calendar anchors must be labelled calendar; numeric-condition anchors must be labelled threshold.
- **Anchor coverage of model labels:** among sentences the model labels calendar or threshold, the share that are anchor-positive. The rest are listed. This is *not* precision, because the regex can miss valid phrasings.

**Reading:** anchor recall below 0.9 is a failure.

## V3. Perturbation and paraphrase tests (primary model, frozen 290-sentence sample paragraphs)

Each edit replaces one sentence inside its paragraph. The paragraph is then re-labelled.

| Test | Edit | Expected |
|---|---|---|
| P1 date to vague | In V2 calendar anchors, replace the calendar expression with "for some time" | calendar becomes qualitative_duration |
| P2 make-up deletion | In sentences matching the make-up phrase, delete "With inflation running persistently below this longer-run goal, " and " so that inflation averages 2 percent over time" when present | c_memory yes becomes no |
| P3 make-up insertion | In sentences stating the 2 percent longer-run goal without make-up language, append "; because inflation has run persistently below 2 percent, the Committee will aim for inflation moderately above 2 percent for some time so that it averages 2 percent over time." | c_memory no becomes yes |
| P4 paraphrase | `google/gemini-3.8-flash` paraphrases each sample sentence, keeping every date, number, condition and direction. The paraphrase is checked to retain the same digits. | Labels unchanged |
| R repeat | Identical request re-sent (variant `rep1`) | Labels unchanged (noise floor for P4) |

P1–P3 use corpus sentences that match the stated patterns. They are not restricted to the 290 sample when the sample has fewer than 10 cases.

**Metrics:**
- the flip rate for P1–P3;
- per-dimension agreement for P4 and R.

**Reading:**
- a flip rate below 0.8 is a failure;
- P4 agreement more than 5 points below R agreement means the labels are wording-sensitive.

## V4. Cross-model reliability

- **Krippendorff's α (nominal)** across the four LLMs, per dimension (b_type, b_conditional, b_direction, c_memory, d_mechanism, e_uncertainty). It is computed on the full corpus at the boilerplate-group level and on the 290 sample. A keyword baseline is reported alongside, but not in α.
- **Pairwise agreement** with the primary model.
- **Within-model stability:** the R test above.

**Reading:** α ≥ 0.8 is reliable, and 0.667–0.8 is tentative (Krippendorff's conventions). This establishes reliability only.

## V5. External validity against market-based series

**Series:**
- the Jarociński–Karadi (2020, updated) monetary-policy and central-bank-information shocks per FOMC announcement;
- the Swanson (2021) forward-guidance factor, if obtainable without purchase.

The sample is scheduled statements in the overlap of the label and shock series.

**Tests** (with ΔE_t computed against the previous scheduled statement):
1. **5a:** the mean of |FG factor| where ΔE_t ≠ 0 versus where ΔE_t = 0. This is a difference in means, with a permutation p-value (10,000 draws, seed 20261208). Expected: larger when explicitness changes.
2. **5b:** the same test with |JK monetary-policy shock| in place of |FG factor|.
3. **5c:** the Spearman correlation between the FG factor and the change in guidance direction. Direction scores are tighter +1, easier −1, otherwise 0, taking the statement's modal non-zero value. Expected: positive.

Results are reported whatever the sign or significance. Labels from the primary model are used, with the four-model majority vote as a robustness check. If the Swanson factor cannot be obtained, 5a and 5c are reported as not run.

## Keyword baseline

A fixed regex labeller is defined in `text_validation.py`, before scoring. It is evaluated on V1–V3 alongside the LLMs, which shows how much the LLMs add over keywords.

## Change log

- **December 8, 2026 (before V5 was computed): substitute for the Swanson factor.**
  - *Why:* the Swanson (2021) factors are not posted as data on the author's site; only the papers are.
  - *Change:* 5a and 5c therefore use a **constructed path surprise**, a simplified version of the Gürkaynak–Sack–Swanson approach. It is the ED4 surprise residualized on the current-meeting MP1 surprise, by OLS over all announcements with both series, from the Jarociński–Karadi raw-surprise file (`source_data/fomc_surprises_jk.csv`, CC BY 4.0).
  - *Interpretation:* it is not Swanson's published factor, and results are labelled accordingly. 5b is unchanged. The plan said 5a and 5c would be "not run" in this case; running them with the substitute is the change, and it is disclosed here.
- **December 8, 2026 (after P2 was first scored): P2 edit corrected.**
  - *Problem:* the specified deletion string "With inflation running persistently below this longer-run goal, " misses the variant "With inflation having run persistently below this longer-run goal, " used in four of the seven matched sentences. In those, the past-shortfall clause stayed in the edited sentence, so `c_memory = yes` remained the correct label and the case did not test what P2 intends.
  - *Change:* the deletion list now includes both wordings.
  - *Reporting:* both results are reported. As specified: 3 of 7 flipped, in `v3_perturbations_as_specified.csv`. Corrected: in `v3_perturbations.csv`.
- **December 8, 2026 (after V1 was first scored): corrected V1 threshold reference.**
  - *Problem:* the frozen phrase `6-1/2 percent` also matches two May–June 2000 sentences that set the funds-rate *level* at 6½ percent, and a March 2014 sentence that only mentions the threshold. These are not threshold guidance, and every model correctly labels them `none`.
  - *Change:* a corrected reference, `unemployment_threshold_corrected`, also requires "unemployment" and a forward-looking cue.
  - *Reporting:* both rows are reported. The as-specified row shows recall 4 of 7 groups for the primary model.
- **December 8, 2026 (after V4 was first scored): sensitivity column added.** V4 adds `alpha_failures_as_missing`, which treats parse and span failures as missing rather than as a category, and reports the number of positive groups. The plan's α, which counts failures as a category, is still reported as the main figure.
