# Stage D: what published evidence says about λ, λᵢ and h

December 8, 2026. This note decides **which regions of the belief space** published evidence supports. It does not estimate the parameters. The source extractions are:

- `docs/communication/evidence/LAB_EVIDENCE.md`: 12 laboratory papers.
- `docs/communication/evidence/SURVEY_EVIDENCE.md`: 14 survey and survey-experiment sources.

Each extraction gives the citation, the URL opened, the version, a quote of at most 25 words with its page, and the mapping caveat. Sources that could not be opened carry no numbers. Five load-bearing claims were re-checked by a separate pass against the original documents. Its outcome is recorded in the "Verification" section below.

## Why this is a bound, not an estimate

In the model, λ, λᵢ and h are **weights of one representative decision maker**. The evidence measures different things:
- **Lab studies:** shares of subjects whose best-fitting forecasting rule is model-consistent. The classification is winner-take-all, so partial users count as non-rational.
- **Surveys:** awareness, knowledge, and **updating weights** after an information treatment. An updating weight is a Kalman-type gain, not a population share.
- **Who is measured:** households, firm CEOs and professional forecasters, while the model applies one λ to both the demand block (households) and the price block (firms).
- **When:** one-off episodes (August 2020, the ECB strategy review of July 2021), and lab periods that are not quarters.

None of these maps one-for-one onto a model weight. The evidence can rule regions in or out, and can say which agents are close to which corner. It cannot identify a point.

## What the evidence says

### λ: understanding policy's general-equilibrium implications, including make-up

| Who | Evidence | Reading |
|---|---|---|
| US households | Before the August 2020 announcement, about 10% named both the regime and the 2% target. Asked about hypothetical 1% vs 3% inflation, they answered with the wrong sign under both IT and AIT. Information on AIT and on IT moved expectations about the same, roughly −0.5 pp (Coibion, Gorodnichenko, Knotek & Schoenle 2020/2023). | Make-up reasoning ≈ 0, even when told |
| German households, told about a hypothetical AIT | Expectations shift 12–23 bp in the right direction; the make-up response to an assumed 1% or 3% year is about ±10 bp (Hoffmann et al. 2022). The response rises with trust in the ECB. | Right direction, a small fraction of the model-consistent size |
| Firm CEOs (price setters) | 19–36% put the Fed's target in the 1.5–2.5% band; 20–55% say "don't know" (Candia, Coibion & Gorodnichenko 2020). | Low knowledge; close to households |
| Lab subjects, no projection | Fewer than 5% are classified as rational in every regime, including AIT, PLT and NGDP targeting (Kostyshyna, Petersen & Yang 2022). About 6–11% of forecasts fall within 5 bp of the rational-expectations solution (Mokhtarzadeh & Petersen 2021). 10–20% are best fit as rational (Rholes & Petersen 2020). | 0–0.2 |
| Lab subjects, told about PLT | 72% respond in the right direction, with slopes of 0.37–0.55 of the rational value (Shukayev & Amano 2025). | A weight of about 0.4–0.55 |
| Lab subjects, given outcome projections | 25–45% of forecasts use the published projections (Mokhtarzadeh & Petersen); 48–80% are best fit as rational (Rholes & Petersen). | 0.3–0.8, but only with projections of outcomes |
| Professional forecasters and markets | Market participants' median expected PCE inflation at liftoff rose from 2.0 to 2.3% across the August 2020 announcement (New York Fed surveys of market participants and primary dealers). 85% of SPF long-run CPI forecasts lie in the 1.5–2.5% band. | Close to 1 |

### λᵢ: receiving and believing the announced rate path

| Who | Evidence | Reading |
|---|---|---|
| Households | After policy-rate or forward-guidance treatments, the slope on prior mortgage-rate beliefs is about 0.8, so the signal weight is about 0.2. Guidance beyond about a year adds nothing. Being told the mortgage rate directly gives near-full pass-through (Coibion, Georgarakos, Gorodnichenko & Weber 2023). | About 0.2 (as a weight) |
| Lab subjects, given the rational rate path | 7% (output) and 13% (inflation) of forecasts sit within 5 bp of the rational-expectations solution, which is not distinguishable from no communication (6% and 11%) (Mokhtarzadeh & Petersen 2021). Forward-guidance announcements have about half the effect of announcing past rate changes (Kryvtsov & Petersen 2019/2021). | About 0–0.15 |
| Professional forecasters | SPF disagreement about short rates collapsed after the August 2011 date-based guidance (Andrade, Gaballo, Mengus & Mojon 2019). | Close to 1 for the path itself; heterogeneous about what it means |

### h: perceived hazard that the regime is abandoned

- **No survey or lab study measures it.**
- **The closest proxies are not hazards:**
  - Euro-area consumers' mean probability that the ECB keeps price stability over three years is 43%. Explaining the strategy raised it by 2–5 pp, and part of the rise faded (Ehrmann, Georgarakos & Kenny 2023).
  - German households' trust in the ECB averages 4.7 out of 10.
- **One realized episode:** the FOMC "eliminated the 'makeup' strategy" in August 2025 (Powell, Jackson Hole, 22 August 2025), about 20 quarters after adopting it.
  - A single spell implies a naive hazard of about 0.05 per quarter.
  - That is one draw, not a perceived hazard, and the framework review was scheduled.

## Declared regions

These regions were written **before** the full-surface experiment E6 was run. One probe point, (λ, λᵢ) = (0.2, 0.2), had been computed only to time the tuner. They are coded in `communication_beliefs.bounds.REGIONS` and are not changed after seeing E6.

| Region | λ | λᵢ | Basis |
|---|---|---|---|
| Households (surveys; lab without projections) | 0–0.3 | 0–0.3 | Make-up reasoning ≈ 0; lab rational shares 0–0.2; rate-path weight ≈ 0.2; lab rate-path uptake ≈ 0–0.15. CEOs' knowledge is similar to households', so this region also stands in for price setters. |
| Told directly; lab with outcome projections | 0.3–0.6 | 0–0.3 | PLT slope 0.4–0.55; projections used in 25–45% of forecasts. No evidence that rate paths are used more when explained. |
| Professional forecasters and markets | 0.8–1 | 0.8–1 | Market participants moved with the make-up announcement; SPF disagreement on the rate path collapsed under date-based guidance. |
| Rational-expectations benchmark | 1 | 1 | The baseline paper's setting |

**For h:** E3 and E5 already tabulate results by hazard. The one realized episode (≈ 0.05 per quarter) is reported next to E3's break-even hazards. It is a reference point, not a calibration.

**Which region is relevant:** the agents in the model's demand and price blocks are households and firms. The household region is therefore the evidence-based setting for the economy as modeled. The professional region is an upper bound, relevant only if markets' beliefs governed spending and pricing.

## Verification

A separate pass reopened the original documents for five claims, December 8, 2026. All five were **verified**, with exact sentences and pages:

1. **Mokhtarzadeh & Petersen (SFU dp17-03, pp. 18, 21):** IRProj 0.07 and 0.13, NoComm 0.06 and 0.11, DualProj 0.25 and 0.38.
2. **Kostyshyna, Petersen & Yang (BoC SWP 2022-33, pp. 18, 22):** "Fewer than 5%" rational in any treatment; post-shock 18% (NGDP) and 26% (PLT).
3. **Coibion, Gorodnichenko, Knotek & Schoenle (CEPR DP15307):**
   - 10% identify both regime and target (p. 12, fn. 8).
   - Hearing Fed news went from 24% to 33% (p. 2).
   - The AIT and IT treatments are "effectively indistinguishable" (p. 15).
4. **Coibion, Georgarakos, Gorodnichenko & Weber (draft of September 2021, pp. 19–21):** slope ≈ 0.8, signal weight 0.2; slope 0.02 for direct mortgage-rate information.
   - **Qualification:** the guidance *horizon* has no effect, but the *level* of the guided rate path does.
5. **Powell, 22 August 2025:** "we returned to a framework of flexible inflation targeting and eliminated the 'makeup' strategy."

The other numbers come from the two extraction files, and each one gives its source URL and page.
