# Codebook v0.1 (draft, not frozen): what FOMC statements explain

Purpose: measure *what official communication says* about the parts of policy that the belief model separates. Labels describe text. They do not measure whether anyone read, understood or believed it.

| Model object (BGR_DERIVATION §5) | Text construct |
|---|---|
| \(\lambda_i\): the announced rate path is received and believed | Forward guidance on the **rate path**: its timing and conditionality |
| \(\lambda\): general-equilibrium implications are understood | **Mechanism explanation**; **policy memory** (make-up of past misses) |
| \(h\): the regime survives | Commitment strength and framework references |

## Unit of analysis

- **Coded unit:** one sentence of a post-meeting statement. The labeller sees the whole paragraph but **not** the statement date. Withholding the date stops a model from labelling by what it already knows about each era (for example, "2020, so average inflation targeting"), which would contaminate the V1 timing check.
- **Votes:** vote lines and lists of voters are excluded.
- **Multiple labels:** a sentence may carry several labels.
- **Abstaining:** every dimension has `unclear`. Use it instead of guessing.

## Dimensions

Every positive value in B–E must quote, verbatim, the span of the sentence that justifies it, and list the rule IDs applied. Character offsets are computed from the quote by the pipeline.

### A. Topic (multi-select; context only)
`current_action` · `future_policy` · `economic_assessment` · `outlook` · `risks_uncertainty` · `balance_sheet` · `framework_goals` · `other`

- **A1.** `future_policy` covers any statement about future settings of the policy rate or the balance sheet. It also covers "the stance … remains appropriate", but only when that is explicitly forward-looking.
- **A2.** `outlook` covers forecasts of the economy, not of policy.

### B. Rate-path guidance (only when A includes `future_policy` for the rate)
- **B-type:** `none` · `qualitative_direction` ("additional firming may be appropriate") · `qualitative_duration` ("for some time", "considerable period", "extended period") · `calendar` (a date or horizon) · `threshold` (a numeric or explicit outcome condition) · `unclear`
- **B-conditional:** `yes` if the future action is explicitly tied to economic outcomes ("until…", "as long as…", "depending on…"); otherwise `no`
  - **B1.** Generic data dependence ("will assess incoming information") counts as `yes` only if it attaches to a *specific* future action. Otherwise use `no` and flag it `generic_data_dependence`.
- **B-direction:** `easier` · `tighter` · `unchanged` · `two_sided` · `unclear`

### C. Policy memory (the key new construct)
- **C-memory:** `yes` if the sentence connects future policy, or future inflation or output objectives, to **past misses** of the objectives. Examples: making up past shortfalls; aiming for inflation above target *because* it ran below; averaging over time.
  - **C1.** Describing past inflation without linking it to future action or targets is `no`.
  - **C2.** An *intent* to overshoot that is not justified by past misses is `no`; flag it `overshoot_without_history`.
  - **C3.** Framework language that defines averaging ("average over time", "make up") is `yes`, even without a specific action.
- **C-direction:** `makeup_of_shortfall` · `makeup_of_overshoot` · `symmetric` · `unclear`
- **C-explicitness:** `explicit` (the history is named) · `implicit` (inferable only from context). Measurement uses `explicit`; `implicit` is a sensitivity check.

### D. Mechanism explanation
- **D-mechanism:** `yes` if the sentence states a causal link between a policy action or stance and spending, financial conditions, employment or inflation ("…to support the flow of credit to households…", "…accommodative stance will support further strengthening…").
  - **D1.** A goal statement without a channel ("to foster maximum employment") is `no`.
  - **D2.** A channel through *expectations* gets the extra flag `expectations_channel`.

### E. Uncertainty
- **E-uncertainty:** `yes` if the sentence expresses uncertainty about the outlook or about policy ("uncertainty…", "risks…", "the extent and timing… are uncertain").

### F. Conceptual complexity (computed, not coded)
Computed per statement, following McMahon–Naylor's distinction between conceptual and syntactic complexity:
- **Syntactic:** words per sentence, Flesch–Kincaid grade, number of clauses.
- **Conceptual:** count of technical concepts from a fixed list (e.g. "federal funds rate", "balance sheet", "longer-run goals", "accommodative", "neutral", "inflation expectations"), plus dependency depth.

The McMahon–Naylor index is to be checked against their appendix before it is used. Until then, this is a placeholder.

## Process (revised December 8, 2026: LLM-only, no human labeling)

The project uses **no human annotation of any kind**. Labels come from LLMs constrained to this codebook, with structured output and verbatim evidence spans. Validity rests on evidence that does not require new human labels. The codebook and prompts are frozen **before** any check is scored, and before economic analysis uses the labels.

### Labelling

1. **Primary labeller.** One LLM, with this codebook in the prompt. Output is JSON: one value per dimension, plus `unclear`, evidence spans and rule IDs.
   - Fixed model version, temperature 0, cached raw outputs, hashes of prompt and model ID.
2. **Comparator labellers.** At least two models from different providers, same prompt. A keyword-rule baseline is also run.
3. **Span check.** Every evidence span must occur verbatim in the sentence. Labels with invalid spans are recorded as parse failures, not repaired.

### Validation (all LLM-free or automatic)

| ID | Check | What it establishes |
|---|---|---|
| V1 | **Documented-history validity.** Labels must recover dated, publicly documented shifts in FOMC guidance: "considerable period" (2003); "extended period" (2009–); calendar dates (Aug 2011–Dec 2012); the 6.5% unemployment threshold (Dec 2012–Mar 2014); "patient" (Dec 2014–Mar 2015); average-inflation make-up language (Sep 2020–); "additional policy firming" (2022–23). Reference dates come from exact phrase search in the corpus, not from people. | Recall and timing on known episodes |
| V2 | **Deterministic anchors.** Sentences containing explicit dates or numeric thresholds in a future-policy clause must be labelled `calendar` or `threshold`; regex finds them. | Precision and recall on the objectively decidable subset |
| V3 | **Perturbation tests.** Programmatic minimal edits must flip the label: delete or insert a make-up clause, swap a date for "for some time", remove a conditional clause. Paraphrases written by a *different* model must leave labels unchanged. | Sensitivity to content; invariance to wording |
| V4 | **Cross-model reliability.** Krippendorff's α across the labelling models, and stability across repeated runs and reordered prompts. | Reliability. Not validity: models can share errors |
| V5 | **External validity.** Prespecified tests against public market-based series: path-guidance explicitness against the Swanson (2021) forward-guidance factor and Jarociński–Karadi policy shocks. Results are reported whatever the sign. | Whether labels track something markets respond to |

**Optional V6, benchmark competence.** Run the same pipeline on related tasks with *existing public* human labels (Trillion Dollar Words stance; WCB forward-looking and certainty), and report accuracy. This would use no new human labelling. **Not run: the user declined it on December 8, 2026.** Validation rests on V1–V5 alone.

**Frozen evaluation set.** The 290-sentence stratified sample (`data/communication/annotations/sample_v0.1_design.csv`) remains the fixed set for V3 and V4 and for comparing methods. The blank coder sheets are retired.

**Scaling.** If a compact model is later trained on LLM labels, it is evaluated against the frozen LLM labels and V1–V5. It must not be described as validated against people.

## Known risks

- `C-memory=yes` is rare, mostly 2020–21. Precision and recall will rest on few positives, so report exact counts and intervals.
- Statements reuse boilerplate heavily, so effective sample size is lower than the number of sentences.
- Agreement between LLMs measures reliability, not validity. Shared model biases are undetectable by V4. V1, V2, V3 and V5 carry the validity argument.
