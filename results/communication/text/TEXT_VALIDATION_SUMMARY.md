# LLM text labels for FOMC statements: run and validation (December 8, 2026)

**No human labelling was used.** The tests, metrics and pass thresholds were fixed in `docs/communication/VALIDATION_PLAN.md` (commit `d4af956`) before the full run. Every later change is listed in that file's change log, with the as-specified result kept.

## What was run

| | |
|---|---|
| Corpus | 220 FOMC post-meeting statements, February 2000–December 2025. 2,842 sentences; 1,344 boilerplate groups; 638 unique paragraphs |
| Unit | One call per unique paragraph. All of its sentences are labelled; the date is withheld |
| Prompt | v1.0. The system prompt is codebook §Unit–§E plus instructions; its SHA-256 begins `ebbdb131e33b` |
| Primary model | `gpt-5.4-2026-03-05`, OpenAI, reasoning effort low |
| Comparators | `anthropic/claude-sonnet-5.5`, `google/gemini-3.8-flash` and `deepseek/deepseek-v4.1-flash`, via OpenRouter |
| Parse and span checks | 2,842 of 2,842 sentences ok for GPT-5.4, Sonnet and Gemini. DeepSeek had 39 parse failures (1.4%), counted as failures and not retried. No span failures |
| Cost | $27.90 in total. Corpus runs: GPT-5.4 $4.45, Sonnet $9.18, Gemini $6.88, DeepSeek $1.76. Checks: $5.63 |
| Raw outputs | `data/communication/llm_labels/cache/*.jsonl`, keyed by a hash of the full request. Re-running costs nothing |

Reproduce:
```bash
uv run python -m communication_beliefs.labels gpt54 sonnet55 gemini38f dsv41f --scope corpus
```
```bash
uv run python -m communication_beliefs.text_validation
```
```bash
uv run python scripts/communication_text_figure.py
```

## Results against the frozen criteria

| Check | Result (primary model) | Plan's bar | Reading |
|---|---|---|---|
| **V1** Recall on documented episodes (groups) | 1.00 on considerable period (2/2), extended period (5/5), calendar (4/4), patient (3/3), make-up (2/2) and firming (7/7). Threshold: 4/7 as specified, 4/4 with the corrected reference | ≥ 0.8 | Pass, after the logged reference correction. The three as-specified "misses" are the 2000 rate-level sentences ("to 6-1/2 percent") and a 2014 sentence that only mentions the threshold. All four models correctly label them `none` |
| **V1** Timing, policy memory | Positives occur only from 2020-09-16 to 2021-11-03, exactly the make-up phrase window. No statement outside it | Listed | Pass. Memory labels do not appear in eras whose language lacks it, even though the date was withheld |
| **V1** Timing, calendar/threshold | 36 positive instances are not phrase-matched, in 27 statements outside the 2011–14 window. Listed in `v1_positives_not_phrase_matched.csv` | Listed, not adjudicated | Mostly outcome-based guidance missing from the phrase list: 2015 "when it has seen further improvement…", 2020 "until labor market conditions… and inflation has risen to 2 percent", 2024 "until it has gained greater confidence…". Some are borderline: "unlikely at the April meeting" counted as calendar, and one 2001 sentence about the intermeeting period |
| **V2** Anchor recall | Calendar 11/11 instances (4/4 groups). Threshold 12/12 (4/4) | ≥ 0.9 | Pass. Sonnet and Gemini each mislabel 1 of 4 threshold groups (0.75) |
| **V2** Anchor coverage of model labels | 0.39 | Not a precision measure | The model finds calendar and threshold guidance the regex does not define (see V1 timing) |
| **V3** P1 date replaced by "for some time" | 5/5 flip to duration (4 distinct edits) | ≥ 0.8 | Pass |
| **V3** P2 make-up clause deleted | 3/7 as specified; **7/7 corrected** (2 distinct edits) | ≥ 0.8 | As-specified edit was faulty (logged): it missed the "having run persistently below" wording, so the history clause remained and `yes` stayed correct. With the clause removed, every case flips to `no` and the model sets the C2 flag `overshoot_without_history`, as the codebook requires |
| **V3** P3 make-up clause inserted | 60/60 flip to `yes` (19 distinct edits) | ≥ 0.8 | Pass |
| **V3** P4 paraphrase vs R repeat (290 sentences) | Agreement, paraphrase / repeat: b_type .972/.979; b_conditional .976/.986; b_direction .979/.979; c_memory 1/1; d_mechanism .979/.976; e_uncertainty .972/.990. No paraphrase failed the digit check | Paraphrase not > 5 pts below repeat | Pass. The largest gap is 1.8 points (uncertainty). Run-to-run noise is about 1–3% |
| **V4** Krippendorff α, 4 LLMs, corpus groups (failures as a category / as missing) | b_type .81/.82; b_conditional .82/.83; b_direction .77/.77; **c_memory .51/.72**; d_mechanism .81/.82; e_uncertainty .88/.89. Sample-290: .79–.86 | ≥ .8 reliable; .667–.8 tentative | Reliable for B-type, conditionality, mechanism and uncertainty; tentative for direction. **c_memory α is unstable**: only 4 groups are positive under any model. Of 8 disagreeing groups, 5 are DeepSeek parse failures; 2 are context-dependent September 2020 sentences ("until these outcomes are achieved"). Raw agreement with the primary is 99.4–100% |
| **V5a** \|path surprise\| when guidance type changes | 0.061 vs 0.039 pp; difference .022; one-sided permutation p = .032 (n = 198, 16 changes) | Reported whatever the result | Consistent with the hypothesis. Small number of changes. Uses the constructed path surprise, not Swanson's factor (logged substitution) |
| **V5b** \|JK monetary-policy shock\| when guidance type changes | 0.052 vs 0.031; p = .020 (n = 208, 16 changes) | Same | Consistent |
| **V5c** Path surprise vs change in guidance direction | Spearman −.04 (n = 198, 19 changes) | Expected positive | **Not supported.** Labelled tightening or easing of guidance does not predict the sign of the market path surprise. Plausible reason: markets price the expected direction before the statement, so only the unexpected part moves prices. Not tested further |
| V5 with 4-model majority vote | 5a p = .060, 5b p = .022, 5c ρ = −.07 | Robustness | Same pattern; 5a weaker |

## Keyword baseline (fixed before scoring)

Scored only on the fields it codes (`b_type`, `c_memory`), the regex baseline:
- matches the LLMs on extended period (5/5), calendar (4/4), corrected threshold (4/4), make-up (2/2) and firming (7/7);
- misses considerable period (0/2) and two of three patient groups (1/3);
- by construction, labels only text its patterns describe (anchor coverage 1.00).

V1 and V2 reference sets are themselves defined by phrases, so they favour keyword rules. They show that the LLMs **do not miss** the documented cases. They cannot show the LLMs are better than keywords. The LLMs' additional value is in guidance outside the phrase lists, such as the 2015 and 2020 outcome-based "when/until" wording. Only V5 and the listed out-of-window cases speak to that, and V5 is only partly supportive.

## What this licenses

- **Rate-path explicitness** (`b_type`, Panel A of `figures/communication/text_labels_timeline.png`) can be used as a statement-level text measure. Its known-episode recall, perturbation sensitivity, paraphrase invariance and cross-model reliability are all acceptable. Its change is associated with larger market path surprises (V5a/b, about 16 events, so weak evidence).
- **Policy memory** (`c_memory`) is accurately located: it appears only in September 2020–November 2021, it responds correctly to deleting or inserting a make-up clause, and models disagree on almost nothing. But with about 4 positive groups in 26 years, it is effectively a **dated indicator of one episode**, not a varying series. Any model mapping should treat it that way.
- **Guidance direction** labels are reliable only tentatively (α .77) and failed their external sign test (V5c). Do not use them to sign shocks.
- None of this measures reception, understanding or trust. The labels describe what the Fed wrote. The mapping to λ, λᵢ and h remains an assumption to be tested in Stage D.

## Files

Outputs, in `results/communication/text/`:
- labels: `labels_<model>_corpus.csv`;
- V1: `v1_history.csv` and `v1_positives_not_phrase_matched.csv`;
- V2: `v2_anchors.csv` and `v2_unanchored_model_labels.csv`;
- V3: `v3_perturbations.csv`, `v3_perturbations_as_specified.csv`, `v3_paraphrase_repeat.csv` and `v3_agreement.csv`;
- V4: `v4_alpha.csv` and `v4_pairwise.csv`;
- V5: `v5_market.csv`.

Code: `src/communication_beliefs/labels.py` and `text_validation.py`. Tests: `tests/communication/test_text_labels.py`.
