# Stage A data and license inventory

Checked December 8, 2026, by reading each provider's own page. Nothing in this file has been downloaded into the project. "Partly" means that some claim on the page could not be confirmed (blocked page or missing statement). Recheck licenses before redistributing anything derived from these sources.

## A. Official text (core corpus for Stage B)

| Source | Where | What exists | Terms | Verified |
|---|---|---|---|---|
| FOMC statements, minutes, press-conference pages, 2021– | federalreserve.gov/monetarypolicy/fomccalendars.htm | Statement (HTML/PDF), implementation note, minutes (~3-week lag), press conference page, SEP | Fed website content is public domain; cite the Board; third-party material excluded | Yes |
| FOMC historical materials, 1936–2020 | federalreserve.gov/monetarypolicy/fomc_historical_year.htm (year pages) | Statements, minutes, transcripts (~5-year lag), Greenbook/Bluebook/Tealbook | Public domain | Yes for 2003 and 2020; other years assumed to have the same layout |
| Statement on Longer-Run Goals and Strategy | …/historical-statements-on-longer-run-goals-and-monetary-policy-strategy.htm | PDFs 2012–2026, including the Aug 2020 and Aug 2025 revisions | Public domain | Yes |

Unverified: whether the press-conference links include full transcripts.

## B. Existing annotations (benchmarks only; they do not validate our new labels)

| Source | Where | What exists | Terms | Verified |
|---|---|---|---|---|
| WCB (Shah et al. 2025) | github.com/gtfintechlab/WorldCentralBanks; HF `gtfintechlab/*` | 25k labeled sentences (stance, forward-looking, certainty) across 25 banks, 1996–2024. **Fed subset: 1,000 sentences, from minutes only.** Also a 380k-sentence unlabeled corpus | CC-BY-NC-SA 4.0 (HF cards and README) | Yes; LICENSE file text not displayed |
| Trillion Dollar Words (Shah, Paturi, Chava 2023) | HF `gtfintechlab/fomc_communication`; GitHub fomc-hawkish-dovish | 2,480 FOMC sentences, hawkish/dovish/neutral, plus a RoBERTa model | HF card: CC-BY-NC 4.0 | Yes; there is an open report of mismatched year columns |
| Ornithologist (Jones 2025) | arXiv 2505.09083 | RBA application; taxonomy and one decision tree in the appendix. **No code or prompts released** | Paper CC BY 4.0 | Yes |

## C. Expectations surveys (evidence for Stage D)

| Source | Where | What exists | Terms | Verified |
|---|---|---|---|---|
| NY Fed Survey of Consumer Expectations | newyorkfed.org/microeconomics/sce | Microdata .xlsx 2013–; **core 9-month lag**, modules 18-month lag | NY Fed terms of use; attribution required | Yes |
| Michigan Surveys of Consumers | data.sca.isr.umich.edu | Aggregates; selected microdata via its archive; more via ICPSR | **CC-BY-NC-ND, internal use**; redistribution needs a license | Partly |
| Philadelphia Fed SPF | philadelphiafed.org (SPF page) | Quarterly since 1968, including individual anonymized forecasts | Terms not stated | Partly |
| Coibion–Gorodnichenko–Weber (JPE 2022) | knowledge.uchicago.edu/record/5579 | Appendix with treatments; 113 kB data zip of unknown contents; Nielsen panel probably restricted | CC BY-NC 4.0 | Partly (JPE page blocked) |

## D. Monetary-policy shock series

| Source | Where | What exists | Terms | Verified |
|---|---|---|---|---|
| Jarociński–Karadi | github.com/marekjarocinski/jkshocks_update_fed | Policy vs information shocks per FOMC announcement, 1988–. **Acquired December 8, 2026** as `data/communication/sources/jk_shocks/`: `shocks_fed_jk_t.csv` (sha256 c5dda24c…) and `fomc_surprises_jk.csv` (785cb0ac…), last event 2026-09-16 | Data CC BY 4.0; code BSD-3 | Yes |
| SF Fed event-study database (USMPD) | frbsf.org (US Monetary Policy Event-Study Database) | High-frequency changes around statements, press conferences and minutes; updated Oct 30, 2026 | Not stated | Yes |
| Bauer–Swanson (2023) | frbsf.org (monetary-policy-surprises) | Raw and orthogonalized surprises (.xlsx) | Not stated | Partly (coverage dates) |
| Swanson (2021) factors | sites.socsci.uci.edu/~swanson2 | Fed funds, forward-guidance and asset-purchase (LSAP) factors | Not stated | Checked December 8, 2026: no data file is posted, only papers |
| Handlan text shocks | — | **Not posted**; draft covers 2005–2014 | — | Yes (unavailable) |

## E. News coverage

| Source | What exists | Constraint |
|---|---|---|
| De Fiore et al. (BIS WP 1231) | Factiva API (7 US outlets) plus the FT API; 14,021 articles, 224 meetings, 1994–2023; GPT-4 scoring | Licensed. LLM processing needed licensing agreements. No derived data released |
| GDELT | Free event and theme metadata, 2013– | Not full article text; not enough for explanation coding |

## Consequences for the plan

1. **The Stage B pilot should use FOMC statements, plus press conferences if transcripts are confirmed.** They are public domain and free of license risk.
2. **Existing labels are thin for the Fed and cover different constructs**: 1,000 sentences from minutes, plus Trillion Dollar Words for stance. **Superseded (December 8, 2026):** there is no human coding in this project. Labels come only from LLMs, validated as in `VALIDATION_PLAN.md`. Existing human-labelled sets would be used, if at all, only as the optional V6 benchmark, subject to the user's approval.
3. **Matched news is the binding constraint.** No open full-text source was verified. Options:
   - (a) institutional Factiva/ProQuest access through the user's university, which needs the user to check the terms, including any restrictions on LLM processing;
   - (b) a small manually collected sample within fair-use limits;
   - (c) drop the news channel and frame the paper around official communication.
4. **For the household-belief bridge, use NY Fed SCE microdata first.** It is openly downloadable with attribution, but has a 9-month lag. Michigan's ND/internal-use terms make derived series hard to publish.
5. **For announcement-effect controls, start with Jarociński–Karadi**, which is clearly licensed and separates policy shocks from information shocks.
6. **Non-commercial share-alike terms (WCB) apply to any released derived labels.** Record this in the release manifest.
