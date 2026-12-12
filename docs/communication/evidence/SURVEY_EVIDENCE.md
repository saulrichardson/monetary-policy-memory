# Stage D: Survey and survey-experiment evidence for λ, λᵢ and h

Compiled 2026-12-08. Every number below was read in a source opened in this session. PDFs were fetched with WebFetch and converted to text locally with `pypdf`. Page references use the **PDF page index** ("pdf p."), with the printed page added where it differs. Quotes are verbatim and at most 25 words. Material I could not open is marked **NOT VERIFIED** and has no numbers.

Model mapping used throughout:

- **λ**: share of agents whose inflation and output-gap forecasts are model-consistent, including under a make-up/AIT rule.
- **λᵢ**: share of agents whose rate expectations follow the announced path.
- **h**: perceived quarterly hazard that the regime is abandoned.

## Summary table

| # | Paper | Quantity | Value | Parameter | Main caveat |
|---|---|---|---|---|---|
| 1 | Coibion, Gorodnichenko, Knotek & Schoenle (CEPR DP15307, Sept 2020; JPE Macro 2023) | US households who heard any Fed/monetary-policy news in the prior week | 24% the day before the 27 Aug 2020 AIT announcement; peak 33% the day after; 29% on 8/29–9/1 | λ (upper bound on exposure) | "Heard news" is not the same as understanding it. This is the first draft; the published follow-up numbers come only from a press release (row 1b). |
| 1 | same | Share who correctly name both the regime (IT) and the 2% target, 26 Aug 2020 | 10% (25% of the 40% who chose IT) | λ (pre-AIT knowledge) | The question was asked before AIT; it measures knowledge, not GE reasoning. |
| 1 | same | Make-up test: answer to "inflation 3% in 2021" minus answer to "1%" | Positive on average, the wrong sign for both IT and AIT; AIT-believers do not differ significantly from IT-believers | λ ≈ 0 for make-up reasoning among households | Hypothetical question; small subsamples |
| 1 | same | RCT: AIT information vs IT information, effect on 5-yr inflation expectations | Both about −0.5 pp/yr; "effectively indistinguishable" | λ (households don't process make-up even when told) | Online Qualtrics panel; effects measured immediately |
| 1b | EurekAlert press release on published JPE Macro version | Share identifying AIT, Aug 2021 vs 2020 | "rose slightly to 30%" from about 23% | λ | Secondary source; I did not open the published paper |
| 2 | Hoffmann, Moench, Pavlova & Schultefrankenfeld (Bundesbank DP 17/2022; JME 2022) | Mean 2–3-yr expected inflation, AIT vs IT framing (German households, hypothetical ECB AIT) | 2.03→2.17% (Oct 2020); 2.02→2.15% (Feb 2021); overall 12–23 bp | λ (conditional on being told) | Respondents were told the hypothetical regime. Germany, not the US. Hypothetical ECB. |
| 2 | same | Make-up conditional: told 2021 inflation = 1% (or 3%) | AIT mean about +10 bp (or about −10 bp) relative to IT | λ (direction is right, size is small) | A fully model-consistent agent would move much more (depends on the model) |
| 2 | same | Heterogeneity by trust in the ECB (0–10; mean 4.7, mode 5; about 10% report zero trust) | Effect negative at the 10th percentile of trust, +40 bp at the 90th percentile | λ, h (trust as a credibility proxy) | Trust measures general confidence in the institution, not regime-survival beliefs |
| 2 | same | Durable spending intentions vs inflation expectations | Effect "essentially zero" | Euler link (none) | Uses qualitative "good time to buy" |
| 3 | Ehrmann, Georgarakos & Kenny (ECB WP 2785, Feb 2023) | Euro-area consumers who received no ECB information in the 2 months after the July 2021 strategy review | >50%; the ECB's news reached about 10% | λ (exposure) | Exposure is not understanding |
| 3 | same | Credibility: P(ECB maintains price stability over next 3 yrs) | Mean 43.3%, median 47%, IQR 39 pp; 41.8% in Dec 2021 | h (closest proxy) | Measures belief in outcome success, not regime continuation |
| 3 | same | RCT effect of strategy information on that credibility | T1 about +2 pp; T2 (adds explanation) a further +2.7 pp; about half persists after 3 months | h / λ | Effects decay quickly without repeated communication |
| 4 | Coibion, Georgarakos, Gorodnichenko & Weber (FG and household expectations; JEEA 2023) | Prior-weight slope after FFR or forward-guidance treatment, mortgage-rate expectations | ≈0.8, so signal weight ≈0.2; no gain from guidance horizons beyond current/1 yr | **λᵢ ≈ 0.2 (households)** | Kalman gain is not a population share; the target variable is mortgage rates, not the policy rate |
| 4 | same | Same slope for direct mortgage-rate information | 0.02 (near-full pass-through) | λᵢ (instrument vs target) | Effect dissipates fast |
| 4 | same | Durables response to perceived real rate | −1 pp in the real rate raises P(large durable purchase within 6 months) by 1.1–1.3 pp | Euler link | Partial equilibrium |
| 5 | Coibion, Gorodnichenko & Weber (JPE 2022) | Effect of reading the FOMC statement on 12-month inflation expectations | About −1.2 pp, the same as being told the target or forecast; USA Today article about −0.5 pp | λ (households respond to *direct* information) | Converges more than halfway back within 3 months and fully within 6 months |
| 5 | same | Weight on the prior after the FOMC forecast signal | about 0.2 | λ (updating gain) | Gain is not a share |
| 5 | same | Spending response to a +1 pp inflation expectation | Scanner data: +0.85–0.95% spending; durables purchase probability about −1.5 pp | Euler link (mixed sign) | Durables response has the "wrong" sign |
| 6 | Andrade, Gaballo, Mengus & Mojon (BdF WP 573, 2015; AEJ Macro 2019) | SPF disagreement on 1–2-yr T-bill rate after Aug 2011 date-based FG | Collapses; disagreement on inflation and consumption does not | λᵢ high for professionals, but λ heterogeneous (Delphic vs Odyssean) | No empirical share of "optimists" in the version I opened; α = 0.25 is only illustrative in the model |
| 7 | Dräger, Lamla & Pfajfar (FEDS 2015-035; EER 2016) | Michigan consumers whose expectations are consistent with a Taylor rule | 46% (chance level 33%); Fisher 52%; Phillips 34%; all three 6% | λᵢ / λ (rule-consistency) | Qualitative directions only; 1987–2007; sampling noise |
| 7 | same | SPF forecasts consistent with a Taylor rule; with all three relations | 46%; 31% | λ (professionals) | — |
| 8 | Carvalho & Nechio (FRBSF WP 2012-01, Apr 2014; JME 2014) | Correlation of the share of Taylor-"right" household answers with the unemployment gap | 0.41 (wrong answers: −0.22) | λᵢ (time-varying) | Shares themselves not extracted |
| 9 | Candia, Coibion & Gorodnichenko (Jackson Hole 2020) | US CEOs' perceived Fed target in the 1.5–2.5% bin | 22% (2018Q2), 36% (2019Q2), 19% (2020Q2); "do not know" 55/20/31% | λ for price setters (knowledge) | Knowing the target is not understanding make-up |
| 9 | same | Atlanta Fed BIE firms, same question (2017Q2) | 59% in 1.5–2.5% | λ (firms, upper range) | Different sample and question |
| 9 | same | SPF 5y5y CPI in 1.5–2.5% (2019Q4) | 85% | λ (professionals) | Forecast, not a perceived target |
| 10 | Pfajfar & Winkler (FEDS 2024-036; NY Fed SCE, June 2023) | Households answering the target is 2%; median perceived target | About one third; median 3% | λ | 2023 high-inflation context |
| 10 | same | Pay attention to Fed news at all; at least monthly | 79%; more than half | λ (attention, self-reported) | Self-reported attention far exceeds the measured knowledge in row 1 |
| 11 | Dräger & Nghiem (Mainz DP 1802, 2018; REStat 2021) | Euler-consistent signs in qualitative spending | Spending rises with expected inflation and falls with expected nominal rates; real-rate effect only for financially unconstrained or literate households | Euler link / λ subgroup | Small sample (313 and 183 interviews) plus Bundesbank PHF; marginal-effect magnitudes not extracted |
| 12 | Burke & Ozdagli (Dallas Fed WP 2110, 2021; REStat 2023) | Durables spending per +1 pp expected inflation | +21% (college), +39% (college with mortgage), about −15% (no college, imprecise); nondurables about 0; aggregate ≤1.8% in one quarter | Euler link | ZLB 2009–2012 |
| 13 | Bush, Jendoubi, Raskin & Topa (NY Fed Liberty Street, 18 Dec 2020) | Median expected PCE inflation at liftoff, July→Sept 2020 (bracketing the AIT announcement) | SMP 2.0→2.3%; SPD 2.2→2.3%; unemployment at liftoff 4.5→4.0% | **λ high for market participants**: they incorporated the make-up/reaction-function shift | Medians only; dealers are not price setters |
| 14 | Powell, Jackson Hole speech, 22 Aug 2025 (federalreserve.gov) | Realized regime end | FOMC "eliminated the 'makeup' strategy" | h (realized: about 20 quarters, Aug 2020–Aug 2025) | One realization; not a survey of beliefs |

### Bottom line for calibration

- **λ, households, for AIT/make-up understanding: roughly 0–0.3.**
  - About 10% knew both the regime and the target before AIT (row 1).
  - About 23–30% picked "AIT" as the Fed's strategy after the announcement, while more still picked IT, and those choosing AIT did not reason differently (rows 1 and 1b).
  - When explicitly told, German households move in the make-up direction, but only by about 10 bp (row 2).
- **λ, price setters (CEOs):** knowledge of even the 2% target is about 20–35% (row 9).
- **λ, professionals and markets:** high. Medians shifted in the make-up direction within a month of the announcement (row 13), and SPF consistency is higher than for consumers (row 7).
- **λᵢ, households:** the information weight on policy-rate guidance is about 0.2 (row 4). This is a Kalman gain, not a share; a "share-equivalent" interpretation needs the mixture model's own mapping.
- **λᵢ, professionals:** rate forecasts coordinate on date-based guidance (row 6), which suggests λᵢ near 1 for that group.
- **h:** no survey measures regime-*survival* beliefs directly.
  - The nearest proxies are ECB credibility (43% probability of maintaining price stability over 3 years, row 3) and trust in the ECB (mean 4.7/10, row 2). Neither is a hazard of abandoning a make-up rule.
  - The realized FAIT spell lasted about 20 quarters (row 14). That implies a naive constant hazard of about 1/20 = 0.05 per quarter. This is my arithmetic from a single realization, not a published estimate.

---

## 1. Coibion, Gorodnichenko, Knotek & Schoenle, "Average Inflation Targeting and Household Expectations"

- **Citation.** CEPR Discussion Paper DP15307 (published 18 Sept 2020; first draft 11 Sept 2020). Also NBER WP 27836 and Cleveland Fed WP 20-26/20-26R. Published in *Journal of Political Economy Macroeconomics* 1(2), 2023, 403–446.
- **Opened.**
  - CEPR PDF: https://repec.cepr.org/repec/cpr/ceprdp/DP15307.pdf
  - Cleveland Fed landing page: https://www.clevelandfed.org/newsroom-and-events/publications/working-papers/2020-working-papers/wp-2026-average-inflation-targeting-and-household--expectations
  - VoxEU column: https://cepr.org/voxeu/columns/average-inflation-targeting-and-household-expectations
  - Not reachable: the NBER page (HTTP 502) and the Cleveland Fed "wp-2026r" PDF (404).
- **Design.** Daily online survey of US consumers sponsored by the Cleveland Fed and administered by Qualtrics, weighted to population, running since March 2020. Questions were fielded around Powell's 27 Aug 2020 Jackson Hole speech. There were two components:
  - A difference-in-differences on households who heard news, before vs after the announcement.
  - An RCT with three arms: control, an IT information treatment, and an AIT information treatment (AEA RCT registry AEARCTR-0006425).
- **Quantities.**
  - Exposure: "rises from 24% on the day prior to the announcement to a high of just 33% on the day after the announcement" (pdf p. 6 / printed p. 2). The share falls "back to 29% on average between 8/29 and 9/1" (pdf p. 13 / printed p. 9).
  - Pre-announcement knowledge (footnote 8, pdf p. 16 / printed p. 12): "only 10 percent of the sample could correctly identify the policy regime and the target." This is 25% of the 40% who chose traditional IT.
  - Content of news: before the announcement, about one in three who heard news said it concerned new Fed strategies; after it, "to about 45%" (pdf p. 14 / printed p. 10).
  - Make-up test (pdf p. 17 / printed p. 13):
    - Respondents were asked what inflation the Fed would aim for after 2021 inflation of 1% vs 3%.
    - "We consistently find that the differences are positive, contrary to the implications of either traditional inflation targeting or average inflation targeting."
    - Those choosing AIT (a little under one third of the sample) and those choosing IT (a little over one third) "are not significantly different from one another."
  - RCT (pdf p. 19 / printed p. 15):
    - "both AIT and IT treatments lead to lower average inflation expectations by about 0.5 percentage point per year."
    - Expected GDP growth falls about 0.5 pp and income growth about 0.8 pp.
    - No differential effect of AIT vs IT on mortgage-rate timing or Fed credibility.
- **1b. Published-version follow-up (secondary).** EurekAlert press release (https://www.eurekalert.org/news-releases/988386, 5 May 2023) on the JPE Macro article: the share correctly identifying AIT "rose slightly to 30%" in August 2021 from about 23% in 2020, and more households still believed the Fed pursued IT. **NOT VERIFIED in the paper itself.**
- **Parameter.** λ for households under a make-up rule.
  - Prior knowledge is about 10%.
  - Make-up reasoning is statistically indistinguishable from zero, even among those who say "AIT".
  - Information about AIT produces no effect beyond information about IT.
- **Why the mapping is imperfect.**
  - Choosing "AIT" in a multiple-choice list partly reflects guessing.
  - The hypothetical 1%/3% question asks what the Fed will *aim for*, not what inflation *will be*.
  - The timing is a single event window (busy news day: Hurricane Laura and the RNC).
  - Households are not price setters.

## 2. Hoffmann, Moench, Pavlova & Schultefrankenfeld, "Would Households Understand Average Inflation Targeting?"

- **Citation.** Deutsche Bundesbank Discussion Paper 17/2022 (author order on the DP: Hoffmann, Pavlova, Moench, Schultefrankenfeld). Published in *Journal of Monetary Economics* 129 (Supplement), 2022, S52–S66. Also CEPR DP16786.
- **Opened.** https://bundesbank.de/resource/blob/891576/38266128945d9d0061ad364f52d99ea2/472B63F073F071307366337C94F8C870/2022-05-30-dkp-17-data.pdf. The CEPR PDF returned 403.
- **Design.** RCT in the Bundesbank Online Panel–Households.
  - Wave 10 (Oct 2020, n = 1,903), Wave 13 (Jan 2021, n = 2,342) and Wave 14 (Feb 2021, n = 4,737) (pdf p. 9).
  - Stage 2: all respondents see the current ECB strategy and a hypothetical Fed-style AIT, then give a probabilistic 2–3-yr (or 5–10-yr) forecast.
  - Stage 3: random groups get the current or alternative strategy, possibly with an assumed 2021 inflation of 1% or 3%.
  - Run before the ECB's July 2021 review concluded.
- **Quantities.**
  - Mean expected inflation (pdf p. 13 / printed p. 8): "shifts from 2.03% to 2.17% in the October 2020 wave and from 2.02% to 2.15% in the February 2021 wave."
  - Overall range (pdf p. 7–8): the increase "ranges between 12 and 23 basis points at the two-to-three year horizon across specifications."
  - Make-up conditional (pdf p. 15 / printed p. 9–10): "about 10 basis points higher for AIT than for IT respondents when asked to assume inflation in 2021 to be at 1%," and about 10 bp lower under 3%.
  - Trust (pdf p. 20–21):
    - Trust in the ECB, 0–10, has a "modal value of … 5, with a mean of 4.7"; "about 10 percent of respondents did not show any trust."
    - The AIT effect is negative at the 10th percentile of trust and "strongly positive at 40 bps at the 90th percentile."
    - Respondents with trust below 3 lower their expectations.
  - Consumption (pdf p. 19 / printed p. 14): the effect of inflation expectations on durable-spending intentions "is essentially zero."
- **Parameter.** λ, conditional on full information.
  - Households move in the right direction under make-up.
  - The shift is small. Converting it into λ requires the model's rational-expectations response to the same scenario: λ ≈ observed shift ÷ shift a model-consistent agent would make, if the adaptive group's response to the treatment is about 0.
  - Trust heterogeneity speaks to h, or to credibility-weighted λ.
- **Why the mapping is imperfect.**
  - The treatment *tells* agents the regime, so this is an upper bound relative to an uninformed population.
  - The regime is hypothetical, for the ECB.
  - Expectations come from four-bin histograms.
  - German households differ from US households.

## 3. Ehrmann, Georgarakos & Kenny, "Credibility gains from communicating with the public: evidence from the ECB's new monetary policy strategy"

- **Citation.** ECB Working Paper No. 2785, February 2023 (also CEPR DP17784).
- **Opened.** https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2785~0243b480bf.it.pdf
- **Design.** ECB Consumer Expectations Survey: monthly, more than 10,000 consumers in BE, DE, ES, FR, IT and NL.
  - September 2021: exposure questions plus an RCT with a control group and four arms (T1 describes the target; T2 adds an explanation of the symmetric target and the stabilising role; T3 and T4 add climate or housing elements).
  - Follow-up measurements in December 2021 and March 2022.
- **Quantities.**
  - Exposure (pdf p. 12 / printed p. 11): "more than 50% of respondents revealed that they had not received any information about the ECB."
  - Reach (pdf p. 13 / printed p. 12): "the ECB's news did reach around 10% of respondents." "Nearly 25%" of those who heard something answered "don't know" about what; 22% chose "new strategies."
  - Knowledge of the target, by exposure: almost 60% of those who heard about the ECB vs 47% of those who did not correctly identified the 2% medium-term objective (pdf p. 13).
  - Credibility question: "How likely do you think it is that the ECB will maintain price stability in the euro area economy over the next 3 years?" (pdf p. 14).
    - Mean 43.3%, median 47%, interquartile range 39 pp.
    - December 2021: 41.8% (mean) and 45% (median) (pdf p. 15 / printed p. 14).
  - RCT (pdf p. 19 / printed p. 18): "Treatment 1, the description of the target, raises the likelihood by around 2 percentage points." T2 "generates an additional credibility gain by another 2.7 percentage points."
  - Persistence: the T2 effect is about half after 3 months (significant at 5%) and similar after 6 months (significant at 10%); the other arms fade (pdf p. 21).
- **Parameter.**
  - h: credibility is the nearest available proxy.
  - λ: exposure and understanding of a strategy change.
- **Why the mapping is imperfect.**
  - "Maintain price stability" is an outcome probability. It is not the probability that the *regime* (a symmetric 2% target) continues.
  - The ECB change was not a make-up rule.
  - It is a pricing-free subjective probability, so it cannot be compared directly with a market-implied hazard.

## 4. Coibion, Georgarakos, Gorodnichenko & Weber, "Forward Guidance and Household Expectations"

- **Citation.** Draft of 10 Sept 2021 (first draft Dec 2019). NBER WP 26778 and IZA DP 12979. Published in *Journal of the European Economic Association* 21(5), 2023.
- **Opened.** https://eml.berkeley.edu/~ygorodni/CGGW_FG.pdf. The NBER PDF returned 502.
- **Design.**
  - Chicago Booth Expectations and Attitudes Survey in the Nielsen Homescan panel, about 25,000 US respondents.
  - Waves in March, June and September 2019 (pdf p. 11).
  - 24 treatments, including a control, a placebo, current/past FFR, FFR paths at horizons of 1, 2, 3 years and the longer run (high, central and low trajectories), inflation, and the 30-yr mortgage rate.
- **Quantities.**
  - Prior slope: the control group's slope linking pre- to post-treatment mortgage-rate expectations is 0.996 (pdf p. 21 / printed p. 18–19).
  - Guidance slope (pdf p. 21 / printed p. 20): "A slope of 0.8 … implies that the average weight assigned to signals is only 0.2." The authors add: "We should therefore expect the response of households' expectations of interest rates to be 20% of that of fully informed financial markets."
  - Horizon: guidance at 1-, 2-, 3-yr and longer horizons gives "very similar slope relationships (≈0.8)."
  - Mortgage-rate treatment (pdf p. 22 / printed p. 21): the "estimated slope of the relationship between posteriors and priors is 0.02."
  - Inflation offset: FG treatments also move inflation expectations in an offsetting direction, so pass-through into perceived real rates is limited (abstract).
  - Durables (pdf p. 28 / printed p. 27): "a one percentage point decrease in the perceived real interest rate raises the probability of a large durable goods purchase in the next six months by around 1.1-1.3 percentage points," against a 7.1% baseline.
- **Parameter.** **λᵢ** for households ≈ 0.2 on a signal-weight interpretation. There is no added response to guidance beyond about one year, which matches the bounded-rationality or limited-horizon models the authors cite.
- **Why the mapping is imperfect.**
  - A Kalman gain of 0.2 for every household is observationally different from 20% of households fully adopting the path while 80% ignore it. Cross-sectional slopes cannot separate the two without distributional analysis.
  - The outcome is the 30-yr mortgage rate, not the policy-rate path.
  - The study was fielded away from the ZLB (2019).
  - Treatment is forced exposure.

## 5. Coibion, Gorodnichenko & Weber, "Monetary Policy Communications and Their Effects on Household Inflation Expectations"

- **Citation.** *Journal of Political Economy* 130(6), June 2022, 1537–1584; NBER WP 25482.
- **Opened.** NSF PAR author manuscript: https://par.nsf.gov/servlets/purl/10343086
- **Design.** RCT with nearly 20,000 US individuals in the Nielsen Homescan panel. Eight information types, including recent inflation, the target, the FOMC forecast, the full FOMC statement and a USA Today article. Follow-up waves were in May/June 2018. Spending is measured from the survey and from scanner data.
- **Quantities.**
  - Simple statistics (pdf p. 4 / printed p. 1540): "reduces households' average forecast of inflation by 1.0–1.2 percentage points."
  - FOMC statement (pdf p. 4): the full statement reduced "the average inflation expectation by about 1.2 percentage points."
  - USA Today article (abstract and pdf p. 22): reduced expectations "by only 0.5 percentage points relative to the control group."
  - Weight on prior after the FOMC forecast (pdf p. 29 / printed p. 1565): "only around 0.2."
  - Persistence: treated households had converged more than halfway back to the control group after 3 months and fully after 6 months (pdf p. 4).
  - Spending (pdf p. 39): +1 pp expected inflation raises scanner-measured spending by "0.85%–0.95%."
  - Durables (pdf p. 41): the probability of a large durable purchase falls "by about 1.5 percentage points."
- **Parameter.** λ, in the sense of the speed of updating when informed. It also bears on the Euler link, where signs are mixed: nondurables rise, durables fall.
- **Why the mapping is imperfect.**
  - Forced reading; the realistic channel (news media) has about half the effect.
  - Effects are transitory, which suggests a low *steady-state* λ even if the updating gain is high.
  - Inflation information only, not make-up or path guidance.

## 6. Andrade, Gaballo, Mengus & Mojon, "Forward Guidance and Heterogeneous Beliefs"

- **Citation.** Banque de France Document de Travail No. 573 (2015). Published in *AEJ: Macroeconomics* 11(3), 2019, 1–29. Also BIS WP 750 (2018) and CEPR DP12650.
- **Opened.**
  - BdF PDF: https://publications.banque-france.fr/sites/default/files/medias/documents/working-paper_573_2015.pdf
  - BIS landing summary: https://www.bis.org/publ/work750.pdf
- **Design.** US Survey of Professional Forecasters, 1982Q2–2014Q4. Interquartile-range disagreement on the 3-month T-bill rate, CPI inflation and consumption growth at 1Q, 1Y and 2Y horizons. Tests for a break at the August 2011 date-based guidance, followed by an NK model with optimists and pessimists.
- **Quantities.**
  - "'date-based' statements … were associated with a strong coordination of opinions of short (1Q) but also medium term (1Y/2Y) nominal interest rate forecasts" (pdf p. 15 / printed p. 13).
  - Disagreement on inflation and consumption did not fall below historical norms, and the normal-times link between rate disagreement and fundamentals disagreement "completely disappeared" (pdf p. 17).
  - The 2011Q3 distribution of 2-yr inflation forecast revisions shows "two groups of forecasters clearly emerged" (pdf p. 16).
  - Model illustration: a "fraction α = .25 of pessimists" (Figure 7 caption, pdf p. 48). This is a modelling assumption, not an estimate.
- **Parameter.**
  - λᵢ for professionals is close to 1: they adopt the announced path.
  - λ is heterogeneous: some read the guidance as commitment (Odyssean), others as bad news (Delphic).
- **Why the mapping is imperfect.**
  - No measured share of optimists in the version I opened. The published AEJ version may classify forecasters, but that is **NOT VERIFIED**.
  - SPF forecasters are not households or price setters.
  - Coordination on the path does not tell you whether agents understand the GE implications.

## 7. Dräger, Lamla & Pfajfar, "Are Survey Expectations Theory-Consistent? The Role of Central Bank Communication and News"

- **Citation.** FEDS 2015-035 (4 May 2015). Published in *European Economic Review* 85 (2016), 84–111.
- **Opened.** https://www.federalreserve.gov/econresdata/feds/2015/files/2015035pap.pdf
- **Design.**
  - Consumers: Michigan Survey microdata from Aug 1987, with the Taylor rule assessed to 2007m12.
  - Professionals: SPF.
  - Qualitative consistency of joint answers with the Fisher equation, the Phillips curve and the Taylor rule, related to communication and news measures.
- **Quantities.**
  - Consumers (pdf p. 14 / printed p. 12): "About 34% of consumers … are consistent with the Phillips curve … while 46% incorporate the Taylor rule."
  - Consumers: Fisher equation about 52%; all three relations about 6% (chance level 4.6%).
  - Taylor-rule chance level is 33% (pdf p. 10).
  - Professionals (pdf p. 5 and later): "about half of the population of consumers as well as professionals have consistent expectations" on the Taylor rule. SPF (pdf pp. 29–31): Fisher 84%, Phillips 50%, Taylor 46%, all three 31%.
- **Parameter.** λᵢ and λ as "share whose rate expectations respect the reaction function." The above-chance margin is about 13 pp (46% vs 33%).
- **Why the mapping is imperfect.**
  - Direction-only consistency is weaker than following an announced path.
  - Chance agreement inflates raw shares.
  - The sample predates FAIT and the ZLB.

## 8. Carvalho & Nechio, "Do People Understand Monetary Policy?"

- **Citation.** FRBSF Working Paper 2012-01 (April 2014 version). Published in *Journal of Monetary Economics* 66 (2014).
- **Opened.** https://www.frbsf.org/economic-research/files/wp12-01bk.pdf
- **Design.** Michigan Survey, Aug 1987–Dec 2007. Partial-effects tests of whether expected rate changes co-move with expected inflation and unemployment as a Taylor rule implies; SPF comparison.
- **Quantities.**
  - The abstract finds "some households form their expectations in a way that is consistent with a Taylor (1993)-type rule."
  - Inflation partial effects are all Taylor-consistent. For unemployment, "only one out of four partial effects are consistent" (pdf p. 12).
  - Correlation of the share of "right" answers with the CBO unemployment gap is 0.41; for "wrong" answers it is −0.22 (pdf p. 14). The minus sign was lost in PDF extraction; the text confirms wrong answers fall in slack periods.
- **Parameter.** λᵢ: partial and time-varying understanding of the reaction function.
- **Why the mapping is imperfect.** Fractions are conditional on answer combinations rather than a population share. Pre-2008 sample. I did not extract the share levels.

## 9. Candia, Coibion & Gorodnichenko, "Communication and the Beliefs of Economic Agents"

- **Citation.** Jackson Hole Economic Policy Symposium 2020 (first draft 31 Aug 2020); NBER WP 27800.
- **Opened.** https://www.kansascityfed.org/documents/7119/GorodnichenkoPaper_JH2020.pdf
- **Design.** Review paper with original data:
  - A US survey of firm CEOs (Survey of Firms' Inflation Expectations) in 2018Q2, 2019Q2 and 2020Q2.
  - Nielsen households in 2018.
  - SPF.
  - Atlanta Fed BIE (2017Q2 special question).
- **Quantities.** From Table 3, pdf p. 43. Shares of responses in the 1.5–2.5% bin for the perceived Fed target:

  | Group | Wave | In 1.5–2.5% | "Do not know" |
  |---|---|---|---|
  | Firms (CEOs) | 2018Q2 | 22.15% | 55.02% |
  | Firms (CEOs) | 2019Q2 | 35.75% | 19.52% |
  | Firms (CEOs) | 2020Q2 | 19.08% | 30.59% |
  | Nielsen households | 2018Q2–Q4 | 15–16% | 40.37% (2018Q2 only) |
  | SPF (5y5y CPI forecast, not a perceived target) | 2019Q4 | 85.19% | — |
  | Atlanta Fed BIE firms | 2017Q2 | 59% | — |

  - Text (pdf p. 25): the CEO "do not know" share "is generally above 20 percent."
  - Footnote 15: the standard deviation of wave-to-wave revisions in the perceived target is 2.8%.
  - Secondhand (pdf p. 27, citing Binder 2020): after the March 2020 rate cuts, "only approximately a third of households were aware."
- **Parameter.** λ for price setters. Knowing the 2% target is a necessary (not sufficient) condition for model-consistent make-up expectations, so 20–36% is an upper bound for CEOs.
- **Why the mapping is imperfect.**
  - Predates or coincides with the AIT announcement.
  - The CEO sample frame differs from the BIE sample frame.
- **Not found.** I did not find an Atlanta Fed survey asking firms specifically about FAIT. The Meyer–Sheng Atlanta Fed WP 2021-12 landing page does not mention it.

## 10. Pfajfar & Winkler, "Households' Preferences Over Inflation and Monetary Policy Tradeoffs"

- **Citation.** FEDS 2024-036 (31 May 2024).
- **Opened.** https://federalreserve.gov/econres/feds/files/2024036pap.pdf
- **Design.** Special module in the NY Fed Survey of Consumer Expectations, fielded June 2023.
- **Quantities.**
  - Perceived target (pdf p. 3): "median response of 3 percent. About one-third of the respondents answer 2 percent."
  - Attention (pdf p. 8): "79 percent of households reported paying some attention to news about the Federal Reserve." More than half report at least monthly attention.
  - Optimal inflation: 41% say deflation is optimal. The authors suggest this could partly reflect a price-level or average-targeting view; that is their speculation (pdf p. 11).
  - Secondhand: Binder & Rodrigue (2018) found 48% said they knew the FOMC target, but only half of those said 2%. Binder & Skinner (2023) found 35% correct. Both are as cited on pdf p. 5; I did **not** open the originals.
- **Parameter.** λ (knowledge in 2023). Self-reported attention is much higher than measured knowledge.
- **Why the mapping is imperfect.** The 2023 high-inflation environment raises attention. No AIT-specific question.

## 11. Dräger & Nghiem, "Are Consumers' Spending Decisions in Line With an Euler Equation?"

- **Citation.** Mainz Gutenberg School DP 1802 (30 Jan 2018). Published in *Review of Economics and Statistics* 103(3), 2021, 580–596.
- **Opened.** https://download.uni-mainz.de/RePEc/pdf/Discussion_Paper_1802.pdf
- **Design.**
  - University of Hamburg household telephone survey: wave 1 from 20 Oct to 23 Dec 2015 (313 interviews); wave 2 from 12 May to 29 June 2016 (183 re-interviews) (pdf p. 13).
  - Bundesbank PHF waves 1–2.
  - Ordered probits of qualitative "past-12-month spending above average" on planned spending and on expected inflation and interest rates.
- **Quantities (qualitative).**
  - Abstract: "current spending is positively correlated with inflation expectations, and negatively with nominal interest rate expectations."
  - The real-rate effect is "only significant for financial market participants, financially unconstrained households and those with high financial literacy."
  - News on inflation and monetary policy strengthens the link.
  - With *quantitative* expectations, the inflation effect is not significant (pdf p. 17).
  - Marginal-effect magnitudes were not extracted.
- **Parameter.** None directly. This tests whether the Euler channel through which λ and λᵢ operate exists, and finds it only for a subgroup. It also suggests the "model-consistent" group overlaps with financially literate and unconstrained households.
- **Why the mapping is imperfect.** Very small samples, qualitative data, Germany at the ZLB.

## 12. Burke & Ozdagli, "Household Inflation Expectations and Consumer Spending: Evidence from Panel Data"

- **Citation.** Dallas Fed WP 2110 (May 17, 2021 draft; dated August 2021). Also Boston Fed WP 20-15. Published in *Review of Economics and Statistics* 105(4), 2023, 948–961.
- **Opened.** https://www.dallasfed.org/~/media/documents/research/papers/2021/wp2110.pdf
- **Design.** RAND American Life Panel: expectations modules plus actual monthly spending, US, mid-2009 to late 2012 (ZLB), with household fixed effects.
- **Quantities (pdf p. 4 / printed p. 2–3).**
  - "a 1 percentage point increase in the household's one-year ahead inflation expectation increases durable goods spending by about 21 percent" for the immediate quarter among college-educated households; 39% if the household also has a mortgage.
  - No-college households: −15% and +12% (imprecise).
  - Nondurables: about 0.
  - Aggregate: "limited to 1.8 percent or less in a single quarter."
  - Unemployment expectations reduce spending broadly.
  - Version note: a search snippet for another version said "1 percent or less"; the version I opened says 1.8%.
- **Parameter.** Euler link only.
- **Why the mapping is imperfect.** The response is concentrated in durables and in educated or mortgaged households. Expectations are not instrumented exogenously.

## 13. Bush, Jendoubi, Raskin & Topa, "How Did Market Perceptions of the FOMC's Reaction Function Change after the Fed's Framework Review?"

- **Citation.** Liberty Street Economics, Federal Reserve Bank of New York, 18 Dec 2020.
- **Opened.** https://libertystreeteconomics.newyorkfed.org/2020/12/how-did-market-perceptions-of-the-fomcs-reaction-function-change-after-the-feds-framework-review
- **Design.** NY Fed Survey of Primary Dealers (SPD) and Survey of Market Participants (SMP), July vs September 2020 waves (bracketing the 27 Aug 2020 announcement), with November 2020 and the 2011–2015 SPD as comparisons.
- **Quantities.**
  - Median expected 12-month headline PCE inflation at liftoff: SMP 2.0% → 2.3%; SPD 2.2% → 2.3%.
  - Median expected unemployment at liftoff: 4.5% → 4.0% in both surveys.
  - The authors say the review "induced a notable shift in market participants' perceptions of the FOMC's reaction function."
  - In the 2011–15 SPD, core PCE at liftoff averaged about 1.4%.
- **Parameter.** λ for market participants is high and fast: they priced in a make-up-style tolerance within one survey cycle.
- **Why the mapping is imperfect.**
  - Medians only, with no individual shares.
  - Dealers and investors are not price setters or households.
  - Expectations "at liftoff" are conditional.
  - Other news between July and September 2020 is not controlled for.

## 14. Fed abandonment of the make-up strategy (realized-regime fact for h)

- **Source.** Jerome H. Powell, speech at Jackson Hole, 22 Aug 2025: https://www.federalreserve.gov/newsevents/speech/powell20250822a.htm
- **Quantity.** "we returned to a framework of flexible inflation targeting and eliminated the 'makeup' strategy." Also: "the idea of an intentional, moderate inflation overshoot had proved irrelevant."
- **Parameter.** h, as an ex-post realization: FAIT lasted from Aug 2020 to Aug 2025, about 20 quarters. A constant-hazard reading gives about 0.05 per quarter. That is my computation, not a survey estimate.
- **Why the mapping is imperfect.**
  - One spell is not a perceived hazard.
  - The Fed reviews its framework about every five years, so abandonment risk is concentrated around scheduled reviews rather than constant.
  - Agents' *perceived* h in 2020–21 is unobserved in every survey found here.

---

## Items NOT VERIFIED or not found

- **NBER pages and PDFs** (w27836, w26778): HTTP 502. Other copies were used instead.
- **CGKS published JPE Macro version** (August 2021 follow-up): only the press-release figures (about 23% → 30%) were seen.
- **Andrade et al. AEJ Macro 2019:** no empirical share of optimists or pessimists in the BdF 2015 version. The published version was not opened.
- **Atlanta Fed survey of firms on FAIT awareness:** none found.
- **Binder & Rodrigue (2018) and Binder & Skinner (2023):** numbers are only as cited in Pfajfar & Winkler (2024).
- **Dräger & Nghiem marginal-effect magnitudes and Carvalho & Nechio share levels:** not extracted from tables.
- **Dräger, Lamla & Pfajfar (JME 2024), "How to limit the spillover…":** located (IMFS WP 168) but not opened, so no numbers.
- **Direct survey evidence on perceived probability of regime abandonment (h):** none found. The NY Fed SME for July 2025 contains no framework-review question; I checked the extracted text.
