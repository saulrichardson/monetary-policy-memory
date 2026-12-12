# Stage D: laboratory and experimental evidence on λ, λᵢ and h

Compiled 2026-12-08. Every number below comes from a document opened in this session. PDFs were fetched with WebFetch and converted to text locally with Ghostscript (`txtwrite`). Verbatim quotes are copied from that extracted text. Only whitespace was restored, because the extraction sometimes ran words together. Page, table and figure references follow the version that was opened, and **the version is stated for each paper**. Working-paper numbers can differ from the published versions.

Model parameters (Brassil–Gibbs–Ryan-style mixture):
- **λ** is the share or weight of model-consistent (RE, GE-aware) inflation and output forecasts. Everyone else uses an adaptive or extrapolative rule.
- **λᵢ** is the share or weight of interest-rate expectations that follow the announced rate path.
- **h** is the perceived quarterly hazard of regime abandonment.

## Summary table

| # | Paper (version opened) | Quantity | Value | Parameter | Main caveat |
|---|---|---|---|---|---|
| 1 | Kostyshyna, Petersen & Yang (BoC SWP 2022-33) | Share of participants best classified as rational / model-consistent (MAE classification), all six regimes (IT, DM, AIT-4, AIT-10, PLT, NGDP) | **< 5% in every treatment**, "in some cases ... close to zero" | λ (lower bound, incl. under make-up regimes) | Best-fit "type" share, not a weight. The horse race is between rules (RE, cognitive discounting, CG, trend, target). Students, 7-person groups, ELB shock |
| 1b | same | Share forecasting in the RE *direction* ("basic rationality"), post-shock, both inflation and output | **PLT 26%, NGDP 18%**. Pre-shock about 50–60% for one variable and about 30% for both, across regimes | λ for history-dependent regimes (generous upper bound) | Direction only. Even "correct-direction" forecasts fall well short of the RE magnitude |
| 1c | same | Share using cognitive discounting (forward-looking but damped) | **< 5% in most treatments; max 11% (NGDP post-shock)** | λ (partial-RE weight) | Same classification caveats |
| 1d | same | Median trend-chasing parameter τ | about 0 (naive) in IT/DM/AIT; **τ ≈ 1 or more in PLT/NGDP** | Adaptive block (1−λ) rule | Shows that history dependence amplifies extrapolation rather than understanding |
| 2 | Mokhtarzadeh & Petersen (Exp. Econ. 2021; Cambridge HTML and SFU WP dp17-03, Feb 2017) | % of forecasts within 5 bp of the CB projection / REE | NoComm: **6% (output), 11% (inflation)** of REE. **IRProj (REE interest-rate path): 7% / 13%**. DualProj (REE inflation and output projections): 25% / 38%. ADProj: 28% / 45% (text), 22% / 42% (Table 5) | **λᵢ** (IRProj, effective use of a rate path) and λ (NoComm, DualProj) | Subjects forecast only inflation and output, not the rate, so "IRProj use" means forecasting the REE outcomes the rate path implies. A 5 bp tolerance is strict, so these are lower bounds |
| 2b | same (WP) | Model threshold: IRProj economy unstable if this share used the rate projection | **> 70%** | λᵢ (theoretical threshold, not an estimate) | Comes from the authors' learning model (Ferrero–Secchi style) |
| 3 | Rholes & Petersen (SFU/TAMU WP Jan 2020; publ. JEBO 2021) | Share classified ex-ante rational (best-fit heuristic) | NoComm: **10–20%**. With REE inflation point projection: **~80% (Group), 48% (Individual)**. Intro: "+72 pp, total 86%" for inexperienced subjects | λ (conditional on a rational CB inflation projection) | Inflation-only, one-dimensional economy. The internal numbers vary (80% vs 86%). It is a projection of the outcome, not of the policy rate |
| 3b | same | % of forecasts within 5 bp of the projection ("credibility") | Point: **41% (t+1), 31% (t+2)** Group. Point&Density: 34–35% / 23%. NoComm within 5 bp of REE: 15% / 11% (Individual) | λ / projection uptake | The same 5 bp strictness as in #2 |
| 4 | Pfajfar & Žakelj (FEDS 2015-045; publ. Macro Dyn. 2018) | % of subjects best fit by each rule (Table 6) | "General model" (REE-form regression) **37%** overall (55.6% with γ=4). Trend extrapolation 26.4% + recursive trend 11.6%. Adaptive 8.8%. Sticky-info 6.5% | λ (upper bound) | The "general model" is an unrestricted regression on lagged data with the REE form. It is not tested RE, and the authors reject RE for all 216 subjects |
| 4b | same | Mean sticky-information weight λ₁ on the REE forecast, among M2 users | **0.11 (T2) to 0.37 (T3)** | λ (as a weight) | Applies only to the about 6.5% of subjects best fit by M2 |
| 5 | Shukayev & Amano (IJCB 2025, revised from BoC WP 2011-18 by Amano, Engle-Warnick & Shukayev) | Subjects with a significantly negative coefficient on the price-level gap after a switch from IT to PLT | **18 of 25 (72%)** at 5% (13 of 25 at 1%). Pooled β = **−0.375 / −0.554** vs RE −1 | λ for PLT understanding: **directional understanding ≈ 0.7; magnitude ≈ 0.4–0.55 of RE** | Exogenous, non-self-referential economy. i.i.d. inflation. One-step nowcast. N=25. The richer model gives an insignificant β |
| 5b | same | Best-fit rule counts under PLT (Table 1) | Trend extrapolation is modal (14/25 IT-PLT; 19/31 and 23/31 PLT-PLT). Anchor-and-adjust on the RE anchor is 6/25 (≈24%) | λ | R²-based model choice among 5 simple rules |
| 6 | Arifovic & Petersen (SFU WP dp15-03, 2015; publ. JEDC 2017) | Share raising forecasts when the history-dependent (state-dependent) inflation target rises | Quantitative SD target: pre-shock **41% (output), 18.5% (inflation)**; post-shock **7% / 14%**. Qualitative DSD: pre 61% / 10%; post 22% / 19% | λ for make-up understanding (and announced-path following) | The target is a make-up-like rule. Counts are individual regressions without significance filtering. "108 individual observations" per treatment |
| 7 | Salle (BoC SWP 2021-53; publ. JEBO 2023) | Rule shares in PLT / AIT treatments | In PLT and AIT-strong, **at least half** use the average of the last two inflation rates (a history-dependent but non-MSV rule). AIT-4: **60%** unclassifiable. AIT-1: about a quarter unclassifiable | λ (make-up understanding: qualitative yes, MSV no) | The MSV-form share is shown only in Fig. 7 (no number in the text). Inflation-only model |
| 8 | Ahrens, Lustenhouwer & Tettamanzi (BERG WP 137, Aug 2018; publ. Macro Dyn. 2023 under a new title) | % of subjects for whom the published CB inflation projection is a significant regressor | **69%** (human CB), 31% (good algorithm), 31% (random). Lagged inflation is significant for 92% without projections | λ (projection-following weight). λᵢ only by analogy | Inflation projection, not a rate path. The coefficient median is 0.82. The working-paper version |
| 9 | Kryvtsov & Petersen (BoC SWP 2019-21; publ. JME 2021) | Forward-guidance effects relative to backward-looking announcements | FWD/COMMIT effects about **half** the size of BACK. BACK cuts price and expenditure forecast responses about 1/3 and about 2/3–3/4 | λᵢ (qualitative: rate guidance is weakly used) | No shares estimated. The working-paper magnitudes differ from the JME abstract |
| 10 | Assenza, Heemeijer, Hommes & Massaro (JME 2021) | HSM weights (no RE rule in the set) | Coordination on a single rule. STR weight about 90% in explosive groups, LAA about 90% in oscillating groups, ADA rising in convergent groups | (1−λ) composition only | The heuristic set excludes RE, so it is not informative about λ directly |
| 11 | Petersen & Rholes (NBER w30117, 2022) | Share using the CB target as their forecast (a "credibility" proxy) after a permanent target increase | Target-nowcast share falls from **6% to < 2%**. **No participant** used the new 30% target for t+1 forecasts. The share using the 10% target falls from 34% to 14% (Baseline) after the shock | h / regime credibility (proxy) | OLG secular-stagnation design, an extreme target change (10 to 30%). Not a hazard |
| 12 | McMahon & Rholes (Oct 2023 draft) | Update weight u* on the CB inflation forecast | **71%** (great track record) to **47%** (terrible). Timing: **64% (Early errors) vs 11% (Late, recent errors)** | Credibility dynamics, h-adjacent | Prolific online individual-choice, US. A weight on a forecast signal, not a regime hazard |
| — | Cornand & M'baye (Macro Dyn. 2018) | — | **NOT VERIFIED** (could not open the full text) | — | — |
| — | Hommes, Massaro & Salle (Econ. Inquiry 2019) | — | **Abstract only** (repository page). No numbers extracted | — | — |

**Bottom line for calibration.** When no projection is given, lab subjects classified as model-consistent make up roughly **0–20%** (KPY < 5%, MP 6–11% of forecasts, RP 10–20%). PZ's 37% is an upper bound from a loose definition. Under history-dependent regimes the share forecasting even in the right *direction* is about **20–30% after a shock** (KPY), and forecasts move only about **40–55%** of the way to RE (Amano). Uptake of an **interest-rate path** is essentially nil (MP: 7–13% of forecasts vs 6–11% without it). Uptake of **inflation/output projections** is much higher (25–45% of forecasts; 48–80% of subjects best fit as rational; 69% significantly influenced). **No lab study estimates a regime-abandonment hazard h.** The closest evidence concerns credibility proxies, which collapse after recent misses or a large regime change.

---

## 1. Kostyshyna, Petersen & Yang: "A Horse Race of Monetary Policy Regimes: An Experimental Investigation"

- **Citation:** Kostyshyna, O., L. Petersen and J. Yang (2022). Bank of Canada Staff Working Paper 2022-33 (last updated July 15, 2022). Also NBER WP 30530 (not opened).
- **URL opened:** https://www.bankofcanada.ca/wp-content/uploads/2022/07/swp2022-33.pdf
- **Design:**
  - Learning-to-forecast (LtF) NK economy.
  - Six regimes between subjects: IT, DM, AIT-4, AIT-10, PLT and NGDP level targeting.
  - Six sessions per treatment, with groups of seven inexperienced participants.
  - "252 undergraduate students from Simon Fraser University and Texas A&M University", May–July 2020 and May–June 2021, online.
  - A large negative demand shock about period 20 pushes economies to the ELB.
  - Each participant's heuristic is chosen by lowest MAE among RE, cognitive discounting (α ∈ [0.1, 0.9]), steady-state/target, constant gain (γ ∈ [0, 1.5]) and trend chasing (τ ∈ [0, 1.5]).
- **Quantities:**
  - (Sec. 6.1.1, p. 18; Figs. 12–13) "Fewer than 5% of participants in any treatment can be classified as rational or model consistent, and in some cases, this share is close to zero."
  - (Sec. 6.1.1, p. 19) "In most treatments, we observe under 5% of participants using cognitive discounting ... the post-shock phase of the NGDP treatment, with 11% of participants." (elided)
  - (Sec. 6.1.1, p. 19) Backward-looking rules dominate: "Together, these backward-looking heuristics make up the majority of participants' forecasts."
  - (p. 19, trend strength, Fig. 14) In IT, DM, AIT-4 and AIT-10 the median τ is "roughly zero, indicative of simple naive forecasting. In PLT and NGDP, trend-chasing is very strong, with parameter τ close to or greater than 1."
  - (Sec. 6.1.3, p. 22) "basic rationality" means forecasting in the direction of the REE relative to the last outcome, following Amano et al. 2011. Pre-shock: "about 50–60% of inexperienced subjects exhibit basic rationality in forecasts of inflation or output, and about 30% of subjects demonstrate it for both forecasts." At the shock, NGDP has 85% for inflation and AIT-10 has 80% for output. Post-shock: "Only 18% of NGDP participants and 26% of PLT participants forecast inflation and output in the correct direction in the post-shock phase."
  - (Sec. 4 simulations, p. 11) Model thresholds: "The threshold share of naive agents is 33% in PLT regime and 45% in NGDP." This is model-implied, not estimated.
  - (Sec. 6.1.5) Credibility proxy, a logit on basic rationality. In IT/DM it rises with deviations from target. In PLT/NGDP there is no consistent response, and for inexperienced NGDP participants it declines with deviations.
- **Treatment:** All six regimes. The < 5% figure applies to every treatment.
- **Parameter mapping:** **λ**, and especially λ under make-up/history-dependent rules (AIT, PLT, NGDP). It is the most direct lab evidence that GE-aware understanding of make-up policy is rare.
- **Why imperfect:**
  1. This is a "best-fit type" share from a discrete horse race, not a mixture weight. A subject whose forecasts are 30% RE and 70% naive would be classified as naive.
  2. RE classification requires matching a precise path in a self-referential economy that itself deviates from REE, which biases the share downward.
  3. Students, a stylized 3-equation NK model, about 2-hour sessions and 1-step-ahead incentives.
  4. "Basic rationality" is direction only, so it is an upper bound on λ.
  5. Not opened: the NBER/published version, which may add PLT communication treatments. The search snippet mentions communication improving PLT, but I did not verify this in the opened text.

## 2. Mokhtarzadeh & Petersen: "Coordinating expectations through central bank projections"

- **Citation:** Mokhtarzadeh, F. and L. Petersen (2021). *Experimental Economics* 24, 883–918. Working version: SFU Dept. of Economics WP 17-03 (Feb 2017).
- **URLs opened:**
  - https://www.cambridge.org/core/journals/experimental-economics/article/coordinating-expectations-through-central-bank-projections/46BE1623055BA71D2189A42DBE93E503 (published HTML, via WebFetch summarisation)
  - http://www.sfu.ca/repec-econ/sfu/sfudps/dp17-03.pdf (full text extracted locally)
- **Design:**
  - 168 undergraduates at SFU (CRABE lab), 24 economies (6 groups of 7 per treatment), two 30-period repetitions.
  - NK IS/NKPC/Taylor rule with an AR(1) natural-rate shock. Subjects forecast output and inflation, not the interest rate.
  - Treatments: NoComm; IRProj (CB publishes an REE-consistent nominal interest-rate projection); DualProj (REE output and inflation projections); ADProj (projections constructed under adaptive expectations).
- **Quantities:**
  - (SFU WP Table 4 note / published Sec. 3.2.4) "NoComm forecasts are within 5 basis points of the REE solution for 6% of output forecasts and 11% of inflation forecasts."
  - (SFU WP p. 18–19) "Nominal interest rate projections have little effect on utilization: utilization marginally increases to a mean of 0.07 (s.d. 0.03) for output forecasts and 0.13 (s.d. 0.06) for inflation forecasts." The difference from NoComm is not significant (Wilcoxon, p > 0.36).
  - (same) DualProj utilization means are 0.25 (output) and 0.38 (inflation). ADProj: 0.28 / 0.45 in the text, but the table bottom row reads 0.22 / 0.42. This internal discrepancy exists in both the WP and the published version.
  - (SFU WP p. 21) "Instability in the IRProj treatment would have occurred had more than 70% of our subjects paid attention to the CB's interest rate projection." This is a model threshold.
  - (SFU WP p. 21) "An average of 7–13% of subjects in the IRProj treatment formed expectations that were within five basis points of the intended REE solution."
  - (published Sec. 3.2.1) Trend-chasing shares fall by "roughly one-half" in IRProj. This is not significant at the session level, and exact shares appear only in Figs. 5–6, which I did not read numerically.
  - (published Sec. 4) Subjects are "roughly three times more likely to effectively utilize inflation and output gap projections" than interest-rate projections.
- **Parameter mapping:**
  - **λᵢ (primary).** Announcing an REE rate path barely moves the share of forecasts consistent with it: the increment over NoComm is about 1–2 pp. If λᵢ is read as "agents who translate the announced path into GE-consistent inflation and output forecasts", this points to a very low value.
  - DualProj gives **λ conditional on outcome projections**: about 25–38% of forecasts.
- **Why imperfect:**
  1. Subjects did not forecast the rate, so the evidence concerns *using* the path to infer outcomes. That is closer to λ×λᵢ jointly than to pure rate expectations (λᵢ in the model governs rate expectations themselves).
  2. A 5 bp tolerance is strict, so the figures are lower bounds on partial use.
  3. Shares of forecasts, not of agents.
  4. Short horizons, students, and a known model.

## 3. Rholes & Petersen: "Should central banks communicate uncertainty in their projections?"

- **Citation:** Rholes, R. and L. Petersen (2021). *JEBO* 183, 320–341. Opened version: working paper, January 2020.
- **URL opened:** https://www.sfu.ca/~lubap/Site/Luba_Petersen_files/Uncertainty_RP2020.pdf
- **Design:**
  - LtF NK economy (inflation only). Subjects forecast t+1 and t+2 inflation and report uncertainty.
  - 3 × 2 between-subject design: {NoComm, Point (5-period-ahead REE inflation point projection), Point&Density} × {Group of 7 with the median aggregated, Individual}.
  - 6 sessions or sequences per cell. Subjects per cell: 39–42 (Table 1). Two 30-period repetitions.
  - Heuristic classification by lowest error among ex-ante rational, Adaptive(1), Target, Naive, Constant Gain and Trend Chasing (Table 7).
- **Quantities:**
  - (Sec. 3, "Heuristics", p. 18) "Without any auxiliary communication, between 10 and 20% of participants in both Group and Individual treatments formulate ex-ante rational expectations."
  - (p. 18–19) "Roughly 80% of Group participants and 48% of Individual participants behave as if they were forming ex-ante rational expectations when they receive Point projections."
  - (Intro p. 2) "point projections increase the proportion of inexperienced participants who forecast one-period-ahead inflation as if they were ex-ante rational by 72 percentage points for a total of 86% of participants". This differs from the "roughly 80%" in the results; I report both.
  - (Intro p. 2–3) "Only 57% of inexperienced participants in density treatments form rational one-period-ahead expectations."
  - (Sec. 3, "Credibility", p. 17; Table 2) % of forecasts within 5 bp of the projection:
    - Point Group 41% (t+1) / 31% (t+2); Point Indiv. 38% / 26%.
    - Point&Density 34% (or 35% in Table 2) / 23% Group; 25% / 17% Indiv.
    - NoComm within 5 bp of REE: 15% / 15% Group, 11% / 11% Indiv. (Table 2).
  - (p. 19) "Between 76 and 87% of participants use the same general heuristic to forecast one- and two-period-ahead inflation."
- **Parameter mapping:** **λ.** The no-communication baseline is 10–20%. With a credible REE inflation projection, a large majority behave as if rational. This shows that λ is highly communication-dependent.
- **Why imperfect:**
  1. A single-equation inflation environment is much simpler than a 3-equation GE.
  2. The "ex-ante rational" heuristic coincides with following the projection, so it measures projection-following rather than independent GE reasoning.
  3. The projection is for inflation, not for the policy rate.
  4. The headline numbers differ between the introduction and the results, and the published version was not opened.

## 4. Pfajfar & Žakelj: "Inflation Expectations and Monetary Policy Design: Evidence from the Laboratory"

- **Citation:** Pfajfar, D. and B. Žakelj (2015). FEDS 2015-045, Federal Reserve Board. Published in *Macroeconomic Dynamics* 22(4), 2018 (not opened).
- **URL opened:** https://www.federalreserve.gov/econresdata/feds/2015/files/2015045pap.pdf
- **Design:**
  - NK LtF with 216 subjects (24 groups of 9; 6 groups per treatment), Pompeu Fabra (2006) and Tilburg (2009). 70 periods; 15,120 inflation forecasts.
  - Treatments: forward-looking Taylor rule with γ = 1.5, 1.35 or 4, and a contemporaneous rule with γ = 1.5.
  - Each subject is assigned the lowest-RMSE rule among 10 models (Table 1).
- **Quantities:**
  - (Sec. 4.2, p. 17, Table 6) "The behavior of about 37% of the subjects is best described by the general model (M6), using all the relevant information to forecast inflation. About 26% of the subjects simply extrapolate the trend (M5) and another 12% ..." The quote is ≤25 words and elided.
  - By treatment (Table 6, % of subjects):

    | Rule | T1 | T2 | T3 | T4 |
    |---|---|---|---|---|
    | M6 general | 33.3 | 29.6 | 55.6 | 29.6 |
    | M5 trend | 33.3 | 29.6 | 13.0 | 29.6 |
    | M3 adaptive CGL | 11.1 | 1.9 | 7.4 | 14.8 |
    | M2 sticky-info | 5.6 | 7.4 | 11.1 | 1.9 |

  - (p. 17) "We can reject rationality under the assumption of homogeneous expectations for each of 216 subjects."
  - (p. 18) Among sticky-information users, the mean weight on the REE forecast is: "The subjects in treatment 3 have the highest average λ (0.37), while those in treatment 2 have the lowest (0.11)." Mean trend coefficient τ₁: 0.53 (T1) to 0.38 (T3).
  - Footnote (FEDS p. 4) notes that the general model "is of the form of Rational Expectations Equilibrium" in some treatments.
- **Parameter mapping:** **λ, as an upper bound.** About 37% use a rule with the REE *functional form*. Aggressive policy (γ = 4) raises it to 56% and halves trend-following, which suggests that λ is endogenous to the policy rule.
- **Why imperfect:**
  1. The M6 coefficients are freely estimated OLS, so "REE form" is not REE coefficients.
  2. RE is formally rejected for everyone.
  3. Inflation-only forecasting, older subject pools, and a non-standard payoff.

## 5. Shukayev & Amano: "Price-Level Targeting and Inflation Expectations: Experimental Evidence"

- **Citation:** Shukayev, M. and R. Amano (2025). *International Journal of Central Banking* 21(3), 185–228. This is a revised version of Amano, Engle-Warnick & Shukayev (2011), Bank of Canada WP 2011-18. I could not open the 2011 WP PDF (redirect to a repository that returned 403), so all numbers here are from the IJCB 2025 version.
- **URL opened:** https://www.ijcb.org/sites/default/files/journal/v21n3/ijcb-v21n3-price-level-targeting-and-inflation-expectations-experimental-evidence.pdf
- **Design:**
  - CIRANO lab, Montreal undergraduates.
  - Simple experiment: i.i.d. inflation under IT. Under PLT the RE forecast is minus the price-level gap.
  - Exogenous dynamics: subjects' forecasts do not feed back into outcomes.
  - Interval forecasts with a quadratic-type payoff. 20 practice periods under IT, then 40 paid IT periods, then 40 paid IT or PLT periods.
  - IT-IT: 29 subjects. IT-PLT: 25. A PLT-PLT session had 31.
  - Richer experiment (Galí–Gertler model): 55 IT-IT and 58 IT-PLT.
- **Quantities:**
  - (Sec. 5.2, p. 208) "out of 25 people who experienced a policy switch from IT to PLT, 22 subjects had a negative estimate of q1, 18 of them were significant at the 5 percent level ... and 13 were significant at the 1 percent level." (elided) For comparison, in the IT game only 3 of 25 were significant at 5%.
  - (Sec. 5.3, Table 3) Pooled random-effects coefficient on the price level under PLT: **−0.375** (col. 2) and **−0.554** (col. 4, controlling for lagged inflation). The RE benchmark is −1. "subjects use this directionality property of PLT, on average, by admitting negative estimates of β ranging between –0.37 and –0.55." (p. 210)
  - Deviations from optimal forecasts occur "approximately 59 percent of the time" under PLT, versus incorrect intervals in 55% of cases under IT.
  - (Fig. 4 text, p. 202) Under PLT participants choose the zero bin 41.7% of the time, versus 32.8% under optimal prediction.
  - (Table 1, p. 206) Best-fit rule counts, IT-PLT session, PLT segment: anchor-and-adjust on the RE anchor 6, naive 1, trend 14, adaptive 4. PLT-PLT: trend 19/31 and 23/31.
  - (Sec. 5.4, Table 4) Richer model: the price-level-gap coefficient under PLT is −0.684 (s.e. 0.545), not significant. The authors call the evidence "not conclusive".
  - Payoff efficiency: 79.8% of the optimal payoff under PLT versus 69.7% under IT (p. 197).
- **Parameter mapping:** **λ for make-up/PLT policy.**
  - About 70% of subjects show *directional* understanding (18/25).
  - The *magnitude* corresponds to a weight of about 0.37–0.55 on the RE price-level-gap response.
  - This is the most direct lab estimate of "understanding of history-dependent policy".
- **Why imperfect:**
  1. Exogenous, non-self-referential data: understanding is easier than in GE with feedback (compare KPY).
  2. N = 25 in the key treatment.
  3. One-step nowcast with a single-page explanation of the regime switch.
  4. The pooled β is a reduced-form slope, not a population share.
  5. The richer model gives an insignificant result.

## 6. Arifovic & Petersen: "Escaping Expectations-Driven Liquidity Traps: Experimental Evidence"

- **Citation:** Arifovic, J. and L. Petersen (2015). SFU Dept. of Economics WP 15-03 (March 2015). Published as "Stabilizing expectations at the zero lower bound: Experimental evidence", *JEDC* 82 (2017), 21–43 (not opened).
- **URL opened:** http://www.sfu.ca/repec-econ/sfu/sfudps/dp15-03.pdf
- **Design:**
  - NK LtF with a ZLB, 9-subject groups, SFU CRABE undergraduates. 6 sessions per treatment, with a large −400 bp crisis shock.
  - Treatments:
    - **Constant Target (CT).**
    - **State-Dependent Target (SD):** a quantitatively communicated target that rises when past inflation and output fall short, i.e. a make-up/PLT-like rule.
    - **Directional SD (DSD):** communicated qualitatively.
    - **Fiscal Policy (FP).**
  - Individual OLS regressions of forecasts on the shock, the lag and the trend, and in SD/DSD on the announced target.
- **Quantities:**
  - (Sec. V, p. 20) "Preshock, 41% (44 out of 108) and 18.5% (20 out of 108) of subjects increased their output and inflation forecasts, respectively, in response to a higher inflation target. Postshock, only 7% (8 subjects) and 14% (15 subjects) continued to do so."
  - DSD (p. 21): "Preshock, 61% (66 subjects) and 10% (11 subjects) increased their output and inflation forecasts in response to higher inflation targets. Postshock, 22% (24 subjects) and 19% (21 subjects)."
  - The median response to the target is negative in SD: −0.16 to −0.32 for output and −0.11 to −0.14 for inflation (p. 20).
  - Median trend coefficients after the shock: CT inflation falls from 0.79 to 0.57; SD rises from 0.66 to 0.85; DSD rises from 0.52 to 0.88 (p. 20).
- **Parameter mapping:** **λ for make-up policy** and partly **λᵢ-like "follow the announced path"**. Only about 10–20% of subjects move inflation forecasts in the direction of a rising make-up target, and this falls after a crisis.
- **Why imperfect:**
  1. The announced object is an inflation target path, not a rate path.
  2. Counts are signs of point estimates, not significance-filtered.
  3. "108 individual observations" appears to pool repetitions (subject × repetition), so these are not 108 distinct people.
  4. A working-paper version.

## 7. Salle: "What to Target? Insights from a Lab Experiment"

- **Citation:** Salle, I. (2021). Bank of Canada Staff Working Paper 2021-53. Published in *JEBO* 212 (2023), 514–533 (not opened).
- **URL opened:** https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-53.pdf
- **Design:**
  - 247 subjects (CREED, Amsterdam; virtual lab).
  - Groups of 7 forecast inflation (short and long run) in a one-dimensional model: inflation, the rate and expectations.
  - 6 groups each in IT, ITcomm, AIT (1 lag), AITstrong, AIT4 (3 lags) and PLT.
  - Persistent disinflationary shock in the first half. 60 periods.
  - Per-subject stepwise regressions on three lags of inflation, own forecasts and the shock. These are mapped to MSV, adaptive, extrapolative, constant and average-of-past-inflation rules.
- **Quantities:**
  - (Sec. 4.4, p. 25; Fig. 7) In PLT and AITstrong, "at least half of the participants use a simple arithmetic average of the last two inflation rates to form their one-step-ahead inflation forecast." This rule is not the MSV form: "simple forecasting heuristics that are not perfect predictors and that are not in line with the MSV solution, but reflect the CB's concern for past failures".
  - (p. 26) AIT4: "60% of the subjects do not fall into any of the pre-established categories." About half use inflation up to lag three. AIT (weak, one lag): "about a quarter of the subjects do not fit into any of the predefined categories".
  - IT and ITcomm behaviour is "virtually identical" (chi-square p ≥ 0.256).
- **Parameter mapping:** **λ under make-up policy.**
  - Subjects can adopt *history-dependent* heuristics that mimic make-up dynamics without being model-consistent.
  - In a mixture model this argues for a third type, or for adaptive rules whose form is regime-dependent, rather than a high λ.
- **Why imperfect:**
  1. The MSV-form share is shown only graphically (Fig. 7), so no number was extracted.
  2. Inflation-only environment.
  3. Stepwise regression classification.
  4. A working-paper version.

## 8. Ahrens, Lustenhouwer & Tettamanzi: "The Stabilizing Role of Forward Guidance: A Macro Experiment"

- **Citation:** Ahrens, S., J. Lustenhouwer and M. Tettamanzi (2018). BERG Working Paper 137, University of Bamberg (version August 31, 2018). Published as "The stabilizing effects of publishing strategic central bank projections", *Macroeconomic Dynamics* 27(3), 2023, 826–868. I did not open the published version (the FU Berlin repository returned 429).
- **URL opened:** https://www.uni-bamberg.de/fileadmin/vwl-macrofinance/Dokumente/BERG_137.pdf
- **Design:**
  - NK LtF following Assenza et al. 168 subjects: 4 treatments × 6 economies × 7 subjects, mostly students.
  - In each group, one subject may be a "central bank forecaster" who publishes a one-period inflation projection and is paid partly on a credibility index.
  - Treatments:
    1. No projection.
    2. Human CB projections.
    3. "Good" computer-algorithm projections.
    4. Random ("bad") projections.
  - Stage III adds a large negative shock or ZLB.
  - Individual regressions of forecasts on lags, the output gap and the published projection, eliminating insignificant regressors.
- **Quantities:**
  - (Sec. 4, p. 14–15; Table 1) "for 69% of the subjects the published projection has a statistically significant effect on their expectations." The median coefficient is 0.818 (T2). In T3 it is 31% (median 1.441), and in T4 (random) 31% (median 0.216).
  - Without projections (T1): "92% of subjects consider the first lag of inflation". Median coefficients are 1.11 on the first lag and −1.14 on the second, i.e. trend-following.
  - With projections, lagged inflation is significant for 47% (T2).
- **Parameter mapping:** **λ as a weight on CB guidance.** It informs **λᵢ** only by analogy (a published inflation path rather than a rate path).
- **Why imperfect:**
  1. Inflation projection, not an interest-rate path.
  2. "Significant regressor" is neither a share of model-consistent agents nor a weight.
  3. The CB forecaster is a strategic subject.
  4. Working paper, not the published version.

## 9. Kryvtsov & Petersen: "Central Bank Communication That Works: Lessons from Lab Experiments"

- **Citation:** Kryvtsov, O. and L. Petersen (2019). Bank of Canada Staff Working Paper 2019-21. Published in *JME* 117 (2021), 760–780 (not opened).
- **URL opened:** https://www.bankofcanada.ca/wp-content/uploads/2019/06/swp2019-21.pdf
- **Design:**
  - 224 inexperienced undergraduates (UBC Vancouver lab). 4 treatments × 8 sessions × 7 subjects. 70 periods.
  - Subjects forecast own price, own expenditure and the nominal interest rate.
  - Treatments:
    - Control.
    - **COM-BACK:** past rate changes announced.
    - **COM-FWD:** qualitative "rate will likely increase/decrease this period".
    - **COM-COMMIT:** time-dependent guidance on the number of periods unchanged.
  - Conditional IRFs of forecasts to demand and monetary shocks.
- **Quantities:**
  - (Sec. 4.1, p. 23) "COM-BACK treatment has the largest effect, reducing price and expenditure forecasts by 33 and 73 bps after two periods ... interest rate forecasts by 16 bps or 40%. ... The effects of FWD and COMMIT communication are smaller by about a half and are less significant." (abridged)
  - (Abstract) "Forward-looking announcements in the form of projections and forward guidance of upcoming rate decisions have less effect on individual forecasts, especially if they do not clarify the timing."
  - (p. 23–24) Treatment effects on interest-rate forecasts "are not very different across treatments". The authors find that the effects "operate via indirect channels, instead of directly via interest rate forecasts".
  - After monetary surprises, forecasts move in the same direction as FIRE (qualitative understanding).
- **Parameter mapping:** **λᵢ (qualitative).**
  - Explicit rate guidance (FWD/COMMIT) has about half the effect of backward-looking announcements.
  - Guidance does not differentially improve rate forecasts, which is consistent with low λᵢ.
  - No share is estimated.
- **Why imperfect:**
  1. Guidance is qualitative and one period ahead, unlike a multi-quarter path.
  2. Effects are IRF differences, not type shares.
  3. Per my search, the JME abstract reports different magnitudes from the WP.

## 10. Assenza, Heemeijer, Hommes & Massaro: "Managing self-organization of expectations through monetary policy: a macro experiment"

- **Citation:** Assenza, T., P. Heemeijer, C. Hommes and D. Massaro (2021). *JME* 117, 170–186.
- **URL opened:** https://pure.uva.nl/ws/files/68110117/1_s2.0_S0304393219302181_main.pdf
- **Design:**
  - CREED Amsterdam: 144 subjects (6 groups of 6 × 4 treatments), mostly undergraduates.
  - NK with Taylor coefficient φπ = 1, 1.005, 1.015 or 1.5. 50 periods. Qualitative information only, and the target is not disclosed.
  - A heuristic-switching model (HSM) with ADA, WTR, STR and LAA rules is fitted (Table 2). **No RE rule is included.**
- **Quantities:**
  - (Sec. 4.2, p. 179–181) Explosive group T1-g4: the STR rule's "weight reaches about 90% by the end of the simulation".
  - Oscillating group T3-g5: "the LAA rule dominates reaching a peak weight of about 90%".
  - Convergent groups: the ADA weight "gradually increases".
  - Groups with lower STR weight are more stable.
- **Parameter mapping:** None directly for λ. It characterizes the composition of the **(1−λ) adaptive block** and shows that it is policy-dependent and self-organizing.
- **Why imperfect:**
  1. HSM weights are evolutionary fitness weights fitted to aggregate data, not measured shares.
  2. There is no RE type.
  3. Results are group-specific illustrations.
  4. The individual-level estimates are in an online appendix I did not open.

## 11. Petersen & Rholes: "Escaping Secular Stagnation with Unconventional Monetary Policy"

- **Citation:** Petersen, L. and R. Rholes (2022). NBER Working Paper 30117.
- **URL opened:** https://www.sfu.ca/~lubap/Site/Luba_Petersen_files/PetersenRholesSecularStagnation.pdf (NBER WP copy)
- **Design:**
  - Overlapping-generations (OLG) secular-stagnation economy (Eggertsson–Mehrotra–Robbins style) at Texas A&M, 2018–2021. Participants forecast inflation and make consumption and saving decisions.
  - Sessions: Baseline 8, HigherTarget 7, NegativeIR 7, NegativeIR+Portfolio 7.
  - A permanent deleveraging shock moves economies toward secular stagnation.
  - Phase 3 interventions: the inflation target rises permanently from 10% to 30%, or the ZLB is removed.
  - Heuristics M1–M7 are classified by MAE. M1 is "Target"; the authors say its share "can also be interpreted as the degree of central bank credibility".
- **Quantities:**
  - (Sec. 6, p. 29–30) After the deleveraging shock, usage of the CB target declines in all treatments: "from 34% to 14% in Baseline, 16% to 6% in HigherTarget, 24% to 4% in NegativeIR, and 16% to 14% in NegativeIR-Portfolio".
  - After the target increase: "the share falls from 6% in Phase 2 to less than 2% in Phase 3". In addition, "no participant perceived the central bank's new inflation target of 30% as credible when forming their one-period ahead inflation forecast".
  - Removing the ZLB raises target use from 4% to 10% (nowcast) and from 6% to 18% (forecast).
- **Parameter mapping:** **h / regime credibility (proxy).** A newly announced regime starts with essentially zero credibility when it is not backed by observed outcomes. Credibility of the old target collapses once it becomes infeasible.
- **Why imperfect:**
  1. A very different (OLG) environment with an extreme target jump.
  2. "Uses target" is a credibility proxy, not a perceived abandonment hazard.
  3. Group sizes were not confirmed in the extracted text.

## 12. McMahon & Rholes: "Building Central Bank Credibility: The Role of Forecast Performance"

- **Citation:** McMahon, M. and R. Rholes (draft October 2023). Hosted at Indiana University economics. AEA RCT registry AEARCTR-0009026.
- **URL opened:** https://economics.indiana.edu/documents/building-central-bank-credibility.pdf
- **Design:**
  - Online individual-choice experiment (Prolific, US). Participants see a 12-quarter history of inflation and CB forecasts, make an initial forecast with a range, then see the CB forecast and update.
  - Credibility is the update rate u* = (updated − initial) / (CB forecast − initial).
  - Treatments vary historical CB forecast precision (Great to Terrible) and the timing of errors (Early vs Late).
- **Quantities:**
  - (Table 5) Mean u* (%): Great 71.16, Good 58.37, Moderate 58.39, Bad 59.70, Terrible 47.31 (N = 528).
  - (Tables 7–8) Timing: Early 64.4, Consistent 58.6, **Late 11.5** (p < .001 vs both).
  - (Sec. 5.3) Recency weights: "approximately 97.95% of her perception of central bank forecast precision on the most recent four quarters" in Late, versus about 67.5% in Early.
- **Parameter mapping:** **Credibility dynamics.** This is the closest to **h**, or to a time-varying λ/λᵢ.
  - A recent spate of CB misses cuts the weight on CB guidance from about 60% to about 11%.
  - Credibility judgements are dominated by the last year.
- **Why imperfect:**
  1. A weight on a forecast signal, not a belief that the regime will be abandoned.
  2. Individual choice, so no GE or strategic feedback.
  3. Online respondents.
  4. Draft version.

---

## Could not verify (no numbers reported)

- **Cornand, C. and C.K. M'baye (2018), "Does Inflation Targeting Matter? An Experimental Investigation", *Macroeconomic Dynamics* 22(2), 362–401.**
  - HAL (halshs-00877409 / 01293709 / 01313095) returned an anti-bot "Access Denied" page.
  - The GATE WP PDF (gate.cnrs.fr/RePEc/2013/1330.pdf) failed with a TLS certificate error.
  - Only the EconPapers abstract was seen, which has no heuristic shares. **No numbers.**
- **Hommes, C., D. Massaro and I. Salle (2019), "Monetary and fiscal policy design at the zero lower bound: Evidence from the lab", *Economic Inquiry* 57(2), 1120–1140.**
  - Only the repository landing page/abstract (dare.uva.nl) was read. It says adaptive learning explains the results and that monetary policy alone does not avoid liquidity traps.
  - The CeNDEF WP URL returned 404. **No numbers.**
- **Pfajfar & Žakelj (2014, JEDC), "Experimental evidence on inflation expectation formation".** Not opened. Its strict rationality tests are cited in #4 but not verified.
- **Published versions not opened:** Kryvtsov & Petersen (JME 2021), Arifovic & Petersen (JEDC 2017), Salle (JEBO 2023), Ahrens et al. (Macro Dyn 2023), Rholes & Petersen (JEBO 2021) and Kostyshyna et al. (NBER/journal). Numbers are from the working-paper versions as stated.
- **Not covered:** Hommes, Massaro & Weber (2019 EER), Mauersberger (JET 2021) and Cornand & Hubert (external validity). These were not searched or opened for lack of time.

## Cross-cutting caveats for mapping to λ, λᵢ and h

1. **Share vs weight.** Lab "type" shares come from winner-take-all classification, while BGR-style λ is a population weight. A subject with partial RE weight is usually classified as non-RE. Amano's slope (0.37–0.55 of RE) and PZ's sticky-information weights (0.11–0.37) are the only weight-like estimates.
2. **Strict tolerance.** The 5 bp "within projection or REE" rules (#2, #3) understate partial use.
3. **Self-reference.** In self-referential GE experiments (KPY, MP, AP) dynamics drift from REE, so RE forecasting is both harder and less rewarded than in exogenous designs (Amano). Lab λ is therefore partly endogenous to the realized path.
4. **Rate path vs outcome projections.** The only direct test of an announced **rate** path (MP IRProj) shows negligible uptake. Outcome (inflation/output) projections are used far more. This distinction maps directly onto λᵢ vs λ in the model.
5. **Make-up policy.** Across KPY, Amano, AP and Salle, subjects understand the *direction* of make-up policy at best partially (about 20–70% depending on design and shock). They under-react in magnitude and often substitute history-dependent heuristics (averages of past inflation) or stronger trend chasing for model-consistent reasoning.
6. **No lab estimate of h.** Credibility proxies (#1 logit, #11, #12) show rapid erosion after visible misses or regime changes, but none elicits a subjective probability of regime abandonment.
7. **External validity.** Subjects are students or online panels, with stylized 1–3 equation economies, 30–80 periods and one-step-ahead incentives. Quarterly calibration of λ or h from period-based lab dynamics requires an assumption that a lab period equals a quarter, which the papers do not establish.
