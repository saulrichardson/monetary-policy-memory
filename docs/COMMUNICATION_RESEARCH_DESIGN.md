# Research design and implementation gates

## 1. Economic design

Begin with Brassil–Gibbs–Ryan's published combination of forward-looking expectations and adaptive learning. Schematically, for an economic variable y:

`Ehat_t[y_(t+h)] = lambda E_t[y_(t+h)] + (1-lambda) E_t^learn[y_(t+h)]`.

Use the source's precise timing and learning law, not this schematic as executable specification. Rational agents must anticipate the learners' behavior. Lambda is initially a belief-mixture parameter, not an observed share of people who understand policy. Keep income/wealth heterogeneity out of the first version; this project concerns belief heterogeneity.

**Critical derivation:** the usual one-period IS equation relies on restrictions that need not hold under arbitrary beliefs. Reproduce the source's infinite-horizon household-demand formulation and its aggregation assumptions. Check its pricing approximation and fuller appendix version. Do not simply insert averaged expectations into the old equations. Document any parameter mapping from Eo–Lie; if the mapping is not exact, report the new economy as a separate published benchmark instead of claiming a nested extension.

Experiments, in order:

1. Full-information/full-trust benchmark and source replication.
2. Vary belief mixture, learning gain, and perceived persistence with credible policy. First freeze policy gains; then retune each family under common constraints and report both comparisons.
3. Add abandonment risk as a separate dimension using a specified common fallback. The old branch solver may require redesign because learner states and post-switch beliefs must be inherited explicitly. Do not average independently simulated economies.
4. Repeat representative markup and demand shocks, then add the zero floor. Report stability, determinacy/solution existence, losses, peak output contraction, negative-gap area, and duration.

Use the same shock, objective, policy freedom, and feasibility constraints for each comparison. Report the scope of grid searches rather than claiming global optimality without evidence. Preserve objective sensitivity. Check equation residuals, limiting cases, independent solutions, horizon dependence, and simulation/covariance agreement where applicable.

## 2. Text design

Start with official FOMC statements over a broad historical span, using complete available years (a practical pilot is 2000–2025, subject to inventory). Add framework statements as contextual documents. Treat press conferences, minutes, and news as distinct genres with distinct release times. Start matched news with a small, access-feasible sample; do not assume a licensed corpus is available.

Define a passage-level codebook with context:

- Policy memory: explicit treatment of past inflation shortfalls/overshoots in future action.
- Conditionality: economic conditions attached to a future action; distinguish conditional guidance from vague language.
- Timing: date, horizon, threshold, exit condition, or unspecified.
- Mechanism explanation: explicit connections between actions, spending, employment, and inflation.
- Conceptual complexity: technical concepts and dependencies; replicate/adapt McMahon–Naylor's published measure rather than merely renaming sentence length.

Keep current action, future stance, economic outlook, and uncertainty distinct. A passage can have multiple labels. Every label must return its source span, document identifier, paragraph context, coding-rule identifier, and an unclear/abstain option. Model-generated justifications are not evidence of actual comprehension.

First manually code roughly 200–300 passages, stratified across periods and including rare relevant cases. Have a second human review a meaningful subset and resolve disagreements. This is a proposed evaluation design, not a claim that human annotation already exists. LLM agreement is not independent human validation. Existing WCB labels can benchmark stance/time/uncertainty, but do not automatically validate our new memory or explanation labels.

Compare rules/dictionaries, taxonomy-guided LLM extraction, and an existing compact encoder/classifier. Embeddings support retrieval, grouping, and duplicate detection. Freeze the codebook and prompts before downstream economic testing. Split by complete document/meeting and hold out periods; duplicated boilerplate must not leak across splits. Save model identifiers, prompt versions, raw outputs, parsing errors, hashes, and annotation changes.

## 3. Scaling without unnecessary complexity

For a few hundred statements, cached structured LLM extraction may be cheaper to maintain than a trained model. For thousands of news documents, use a stronger model to help label a training sample, train a compact classifier, and route ambiguous cases for review. Keep final evaluation human-labeled and untouched by training.

The user's '90%' goal is an engineering objective, not an achieved scientific metric. Suggested gate: the smaller method should be within 2–3 absolute macro-F1 points of the stronger comparator on key labels, preserve recall for rare policy-memory passages, and leave substantive conclusions stable. Report uncertainty, per-class errors, coverage/abstentions, latency, calls/tokens, and costs. Revise this gate based on human agreement and prevalence before seeing economic results. Do not optimize text choices against desired policy rankings.

No custom model training is required unless it improves measured reliability or operating cost. No LLM calls belong inside the macroeconomic solver. Cached labels are the interface.

## 4. Evidence connecting text to beliefs

Separate three validation layers:

1. **Measurement:** do labels correspond to independently coded text content?
2. **Behavior:** does that content predict or experimentally change actual understanding, expectation updating, or trust?
3. **Economics:** does the calibrated model explain independent responses or moments relevant to its mechanism?

Text may reveal what was explained, not whether a person saw, understood, or believed it. Financial-market reactions concern market participants, not automatically households. Futures dispersion, option-implied uncertainty, and cross-person disagreement are different quantities. Announcement reactions can reflect news about fundamentals as well as policy guidance; follow identification lessons from Handlan rather than treating raw rate changes as pure communication shocks.

First assess availability of published experimental data, survey aggregates/microdata, and documented guidance-shock datasets. Record access and license constraints. Compare simple no-text baselines and small prespecified text specifications using chronological evaluation. Treat regime changes and previously inspected samples honestly. Do not undertake a new participant experiment without an appropriate separate plan and approvals.

If an empirical text-to-belief mapping is identified, estimate it on a development sample, test on separate data, and propagate estimation plus text-label uncertainty into the counterfactual. If it is weakly identified, retain externally justified parameter ranges and show policy conclusions across them. Do not invent a logistic link calibrated to produce the desired result. A weak bridge can still support a measurement paper plus a clearly conditional model; it cannot support claims that a particular rewrite changes real output by a quantified amount.

## 5. Counterfactual and success gates

Hold economic content and the actual policy rule fixed when studying improved explanation. Changing both the promised action and wording cannot isolate communication. LLM rewrites can be stress-test artifacts after checking semantic equivalence, but cannot substitute for measured human responses.

Deliver staged artifacts:

| Stage | Deliverable | Advance when |
|---|---|---|
| A: source audit | Dated papers, derivation note, data/license inventory | The model and observation equations are explicit |
| B: text pilot | Codebook, reviewed labels, model/rules benchmark | Key constructs are measured reliably with honest error bounds |
| C: model replication | Source benchmark, independent checks, full-information limit | Numerical and economic differences are understood |
| D: joint design | Frozen protocol and empirical bridge or sensitivity ranges | Text-to-belief claims match available evidence |
| E: counterfactual | Policy-ranking map and response/threshold plots | Results survive reasonable weights, belief parameters, and measurement errors |
| F: paper | Revised argument, code/data/results manifest | A narrow substantive answer is defensible and reproducible |

Possible valuable outcomes: sophisticated policy needs a minimum degree of understanding; credibility dominates communication; memory is robust even with substantial learning; a simpler explanation preserves policy content across media; or the hypothesized text-to-belief relationship is too weak to estimate while robust model bounds remain informative. Do not require a ranking reversal or favorable NLP coefficient. If no substantive joint result survives, narrow to the strongest supported component before expanding architecture.

## 6. Engineering handoff

Create new modules under `src/communication_beliefs/`, with separate fixtures/tests and results paths. Update pyproject package discovery, type/lint scopes, reproduction stages, and release allowlists explicitly; inherited scripts target the baseline package. Preserve existing baseline tests. Avoid copying `.venv`, caches, or historical exploratory runs. Use the retained locked environment initially and record deliberate dependency changes.

Maintain a compact decision log and STATUS.md after each stage. Next owner should know what ran, which data were acquired, which claims failed, and the next exact command. Existing course-repository/submission steps in COURSE_HANDOFF.md remain separate from this research extension; no submission has occurred through this setup.
