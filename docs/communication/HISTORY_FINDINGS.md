# Historical communication experiments — December 10, 2026

## Recommended framing

**When does explaining a policy give the public enough information to anticipate its consequences?**

Separate three objects: the objective (what outcome the bank wants), the response conditions (what developments would change policy), and the mapping into an actual rate path (how much and for how long). A numerical objective is not a complete numerical policy rule. A message can be understood correctly while leaving multiple policy paths possible. The memory model supplies the economic consequence: different durations consistent with qualitative make-up language can produce different stabilization losses.

The larger historical sample strengthens this framing by showing why one timeless “transparency score” is inappropriate. It does not identify a causal effect of language on households, nor calibrate the model's belief weights. We should keep the economic model as a controlled mechanism study and use text to identify what information is and is not specified.

## What was actually prototyped

1. **Broad historical screen:** 326 usable document records, discovered from Harmon's versioned Layer 1 corpus. 251 statement records (1994–2025), 47 first-of-year report records (1979–2025), 15 first-of-year press conferences (2011–2025), and 13 available longer-run framework records (2012–2025). Not all meetings had a statement in the early period; this is corpus availability, not proof of exhaustive institutional coverage. The framework collection omits 2016. The endpoint deliberately excludes incomplete 2026.
2. **Two-model balanced pilot:** 48 frozen document IDs, GPT-5.4 and Gemini 3.8 Flash. One invalid provider response leaves 47 paired classifications. Broad features include targets, conditions, thresholds, calendar guidance, compensation and discretion. Both agree on the numerical-objective classification in all 47 paired cases. Other features are less stable. This is agreement, not accuracy.
3. **Simple diagnostic controls:** 16 cases per model, all 32 correct. These distinguish a target from an observation or forecast, generic monitoring from an action condition, and a threshold from a full formula. They are developmental checks, not a representative held-out historical gold set.
4. **Reading-budget check:** same pilot IDs, full text versus first 1,500 words. This measures access to document content; it does not eliminate length, ordering or document-type effects.
5. **Paired-channel novelty experiment:** 15 same-day statement/press-conference pairs, both models. Rejected as a quantitative main result: GPT labels 13 added action conditions and 15 added discretion qualifications; Gemini labels zero of either. “New beyond broad boilerplate” is too dependent on the interpretation of novelty. Neither model finds a newly specified numerical memory horizon or an adopted complete numerical policy rule in these pairs. These zeros concern the supplied paired question, not every Fed communication.
6. **Focused confirmation on full primary reports:** resolve all 47 annual reports to primary PDFs, then distinguish numerical money-growth ranges and numerical inflation objectives. Two years with filtered initial responses are left unscored. Exact results are in `primary_target_summary.json` and `primary_target_consensus.csv`. This is a targeted descriptive replication of an institutional transition, not a claim to have discovered it.
7. **Primary-source case checks:** original Fed transcript PDFs confirm Bernanke's “thresholds, not triggers” explanation (March 20, 2013, p. 4) and Powell's rejection of a formula for the make-up strategy (January 27, 2021, p. 11). These are useful substantive examples even though the broad novelty classifier failed.

## Source quality materially changed the design

The initial archive is useful for discovery but cannot be treated as a clean homogeneous panel. Six framework records contained only announcements linking to the actual framework; these were replaced with historically dated PDFs. The generic current-framework PDF now points to 2026, so the dated August 2025 file is necessary. A duplicate 2007 statement has a misleading June 18 URL but a June 28 official release date. An August 2025 record is a framework announcement with no extracted text, not a meeting decision; it is excluded. Several report records are only summaries, and the nominal 2015 report was actually a 2016 chart-description page with a misleading filename. The primary report inventory resolves that record to February 24, 2015.

Older report OCR interleaves columns. In the initial broad extraction, a true classification could fail an exact contiguous-quotation check because the model reconstructed a sentence across columns. A quotation failure is **unverified evidence, not evidence of absence**. The `*_raw`, `*_span_valid` and verified-positive columns are stored separately. Initial broad era rates and the broad prototype figure remain exploratory diagnostics, not publication-ready trends. The narrower full-primary-PDF confirmation supersedes the initial report-target screen.

The broad primary run returned 315 valid classifications of 326 records. Eleven incomplete responses marked `content_filter` are retained as missing, not retried around the filter or counted as negative. These are concentrated in some recent guidance episodes, another reason not to use broad feature rates as a clean historical comparison.

## What belongs in the paper

Keep the central question about policy memory and expectations. Add the historical distinction between goals, conditions and a complete rate path, plus the two verified transcript cases. Put the historical sampling and target timeline in an appendix. Do not present model-generated “new information” counts as a validated contribution, convert text labels into household belief parameters, or call the historical descriptive timeline causal validation of the counterfactual model.

The most useful mathematical bridge remains the identified set: a qualitative message permits a range of memory durations; solve the model across those durations and show whether the policy ranking survives. This builds on the existing duration profile and exact synthetic-rule interpretation benchmark. The historical evidence motivates why duration is not pinned down; it does not estimate the probability distribution over possible durations.

## Related work and what we borrow

- Campbell, Evans, Fisher and Justiniano (2012), [Macroeconomic Effects of Federal Reserve Forward Guidance](https://www.chicagofed.org/~/media/publications/working-papers/2012/wp2012-03-pdf.pdf): distinguish forecasts about likely policy from commitments about future actions. Our goals/conditions/path distinction complements this; it is not a new replacement taxonomy for all forward guidance.
- Byun, Fees, Jacobson and Walker (2026), [The Fed's Fine-Tune: Coarse Statements and Predictive Pressers](https://www.federalreserve.gov/econres/feds/files/2026029pap.pdf): motivates comparing communication channels. Our failed novelty measure does not refute their distinct sentiment/prediction findings.
- Derek Harmon (2026), [Monetary Policy Transmission Database, Layer 1](https://doi.org/10.5281/zenodo.21429749), CC BY 4.0: versioned discovery metadata. Primary report PDFs are resolved through the [Federal Reserve report archive](https://www.federalreserve.gov/monetarypolicy/publications/mpr_default.htm).

## Separate correction to the inherited market check

Join shocks and futures surprises by exact event timestamp, not date: May 3, 2005 contains both a scheduled announcement and a later correction. Then use the official June 28, 2007 date rather than the misleading URL date. Corrected primary path sample: 196 unique meetings, 16 guidance changes, one-sided permutation p=0.0325967. Policy-shock sample: 206 meetings, p=0.0211979. Direction correlation remains about -0.045. This modest association remains an external consistency check. No historical extractor was tuned to obtain its p-value.

## Focused confirmation results

Both models completed all 45 eligible primary reports (90 classifications). They agree in all 90 feature-by-report comparisons: monetary-growth ranges in 22/22 reports from 1979–2000, and numerical inflation objectives in all 12 scored reports from 2012–2025. Both also flag the 2009 report, which reports individual participants’ preferred long-run inflation rates, not a formally adopted Committee target. The 2020 and 2021 reports are shown as unscored. This distinction is substantive: numerical specificity and institutional commitment are separate properties. Eleven positive quotations fail strict contiguous-span matching, predominantly because of soft hyphens, PDF ligatures, OCR character substitutions or table ordering; source passages are checked separately and are not silently repaired in the stored labels.

## Reproduction and contribution record

Run `uv run python scripts/reproduce_history.py` from this project to replay all final extraction calls from the saved caches and regenerate descriptive results without network access or charges. The curated source text, source hashes, versioned metadata selection, prompt schemas, request hashes, raw model outputs and primary-source audit passages are retained under `data/communication/history/` and `results/communication/history/`. Re-downloadable HTML/PDF caches are excluded from Git. `history_corpus` reuses the frozen selection when the full archive metadata is unavailable; `history_frameworks` applies primary-framework repairs; `history_primary_reports` retrieves the full annual report PDFs. Reacquisition can reflect source revisions, so the committed text and hashes define this experiment.

The contribution here is the operational distinction between identifying goals and identifying a policy path, its connection to the existing duration mechanism, and the evidence-backed historical test. The monetary-target to inflation-target transition is established institutional history. The broad historical screen also flags numerical Taylor-rule illustrations: such a formula in a report is not evidence that the Fed commits to follow it. The failed paired novelty experiment is retained to prevent reuse as an apparently validated measure.

Verification: 267 tests passed; four added checks cover timestamp uniqueness, the 2007 date correction, duplicate/empty-record exclusions and dated framework replacements. Lint, type checking, offline replay and PDF compilation passed. The rebuilt paper has eight main-text pages and fifteen pages including figures, tables, historical appendix and references; changed pages were visually inspected.
