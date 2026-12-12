# Policy interpretation protocol — frozen before API scoring, 2026-12-09

Question: Which information must a message retain to convey a history-dependent policy rule, and which ambiguities have economic leverage?

Candidate experiments: technical versus equivalent plain language; a worked example; removal of memory length; removal of all policy information; rate-path projection versus a contingent rule; short summarization; structured extraction before symbolic computation; application to historical Fed passages. Synthetic cases use fictional banks, exact arithmetic and new parameter settings. LLM results concern tested software readers, not measured households.

Primary endpoint: exact directional comparison across two hypothetical economic states, including an `undetermined` response when multiple explicitly admissible coefficients imply different answers. Secondary: valid evidence, numeric accuracy on fully specified cases, retention of coefficients in summaries, and consistency across models and held-out coefficients. Three answers are A_higher, B_higher, equal; a fourth is undetermined. A baseline without the explanation and a symbolic structured-information oracle accompany the experiment. No model-generated answer supplies ground truth.

Development: seed 1209; confirmation: seed 1210 with disjoint parameter configurations. Messages, inputs and gold answers are written before calls. Do not change failed cases silently. Save protocol corrections separately. Each request batches eight independently generated questions about one message. Cluster summaries by message; do not treat repeated scenarios as independent human observations. Budgeted cached clients; initial two-model pilot followed by confirmation. API usage and model identifiers retained.

Selection: keep an addition only if it supplies (1) a relevant economic distinction, (2) mechanically verifiable measurement, (3) robustness to new cases/model, and (4) explanatory value beyond keywords/no-message. Ceiling accuracy is a useful negative result for a proposed difficulty claim. Do not demand a positive effect.

Macro bridge: derive conditional discounted-rate exposure to misunderstood memory length with current state fixed. This isolates the interest-rate term in the paper's infinite-horizon spending equation; it is not a new general-equilibrium simulation or a causal estimate of communication. Compare finite and infinite horizons, rate persistence and memory duration; validate closed form against iterative sums. Keep representative-agent belief parameters separate from LLM accuracy.

Historical text: select dated passages by a deterministic episode list, not their measured success. Ask only what is explicitly specified; real policy language is not presumed to identify an exact coefficient. Quote evidence and allow absence. Keyword extraction is a baseline. Historical judgments are a case audit, not independently labeled general accuracy.

Final outputs: immutable cases, cached requests/responses, scored CSVs, selection record, mathematical derivation and checks, figures, concise paper integration, rebuilt and visually inspected PDF.
