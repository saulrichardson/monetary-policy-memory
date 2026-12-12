# Historical communication prototype — December 10, 2026

Question: Did the Fed's expanding communication specify its reaction to economic conditions more clearly, or chiefly expand explanations of objectives/outlooks while retaining discretion?

Use a versioned public corpus (Harmon, Monetary Policy Transmission Database, Zenodo 21429749). Inspect source links and extraction quality; never label internal transcripts as contemporaneous public communication. Frozen endpoint 2025, so incomplete 2026 is excluded. Dates for reports are document dates; no announcement-event study will infer exact public release time from those dates.

Sample, fixed before new LLM calls: all available FOMC statements 1994–2025; first monetary policy report in each calendar year 1979–2025; first press conference in each year 2011–2025 and its same-date statement; all longer-run goals statements through 2025. This spans history with a recurring public-report channel, rather than splicing incompatible texts into one series. Sample counts and gaps must be reported, not assumed complete. Reports are institution-authored; full congressional hearing transcripts are excluded because they mix speakers and exhibits.

Extract evidence-backed dimensions: quantified objective, qualitative objective, assessment/outlook, explicit observable condition linked to a future policy action, numerical action threshold, calendar/time guidance, explicit past-miss compensation, declared discretion/contingency, and a fully numerical executable response rule. Conditions are necessary/sufficient/both/unspecified; a numeric threshold is not automatically a trigger. Record short verbatim support and action/condition pairs. Never score absence of a modern 2% target as absence of an earlier monetary-growth objective.

Prototype in stages: acquisition and source audits; two-model balanced pilot; scale a stable extractor; compare within channel and between channels. Keep document length separate. Supplement whole-document results with a matched word-budget check, interpreted as an access/reading-budget experiment, not proof of removing all length effects. Known context duplicates and repeated annual framework language should not be counted as independent evidence of a trend.

Framings to challenge: monotonic progress toward transparency; shift from quantitative money targets toward contingent rate guidance; press conferences add decision conditions; more text need not identify a complete numerical rule. Prefer a finding stable across source inspection, eras, and extraction specifications. No causal effects on beliefs or outcomes are identified by this descriptive design. The existing memory model is a mechanism case study, not a structural model for every regime.

Historical results remain in a separate research memo until they warrant revising the main argument. Correct the inherited date-only market join independently; do not tune historical text measures to recover a desired p-value.
