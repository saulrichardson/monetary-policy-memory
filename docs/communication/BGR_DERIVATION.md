# Stage A: Brassil–Gibbs–Ryan beliefs inside the Eo–Lie economy

Final implementation note (December 10): spending uses the long-horizon identity; pricing uses the source’s two-period approximation below. Earlier acquisition and next-step notes are retained as dated development history; the final source inventory and release instructions supersede them.

Prepared December 8, 2026. Numerical claims below are produced by
`docs/communication/bgr_stage_a_checks.py` (run:
`uv run python docs/communication/bgr_stage_a_checks.py`).

## 0. Source record

| Item | Status |
|---|---|
| Paper | Brassil, Gibbs and Ryan, *Boundedly Rational Expectations and the Optimality of Flexible Average Inflation Targeting*, RBA RDP 2025-02, April 2025, doi:10.47688/rdp2025-02. |
| Version read | HTML full text, https://www.rba.gov.au/publications/rdp/2025/2025-02/full.html, read December 8, 2026: Sections 2–3, 4.1, 5, Appendices B.1, C.1, D, footnotes. |
| Not yet retained | PDF (1.63 MB), read-me PDF (190 KB) and supplementary-information zip (**1.77 GB**) at `/publications/rdp/2025/2025-02/`. Downloading needs the user's approval. No hashes yet, so no "replication of the authors' code" is claimed. The checks below reproduce printed numbers from the printed equations only. |
| Copyright | RBA site material is under the RBA copyright notice. Equations are restated for research use; no text or figures are copied into deliverables. |

## 1. The source model, stated precisely

Variables: output gap \(x_t\), inflation \(\pi_t\), policy rate \(i_t\), natural rate \(r^n_t\), cost-push \(u_t\). Beliefs about \(z\in\{\pi,x\}\), for \(T\ge t+1\):

\[
\hat E_t z_T=\lambda E_t z_T+(1-\lambda)\rho^{T-t}\omega^z_{t-1},\qquad
\omega^z_t=\rho\omega^z_{t-1}+\rho g\,(z_t-\omega^z_{t-1}).
\]

- \(E_t\) is model-consistent: the rational agents know that learners exist and how they update.
- Learners use data through \(t-1\). Their state \(\omega^z_{t-1}\) is predetermined at \(t\), and \(\omega^z_t\) is known once \(z_t\) is realized.
- \(\lambda,g,\rho\) are common to households and firms and to \(\pi\) and \(x\).
- **Rate expectations are rational for everyone** (main text). The source calls this a best case for communication of the rate path (fn. 8).

Phillips curve, two-period approximation (eq. 10):
\[
\pi_t=\lambda\beta E_t\pi_{t+1}+(1-\lambda)\beta\rho\,\omega^\pi_{t-1}+\kappa x_t+u_t .
\]

Infinite-horizon IS curve (eq. 11), which the source requires because the Euler form is wrong under non-rational beliefs:
\[
x_t=(1-\beta)\sum_{T\ge t}\beta^{T-t}\hat E_t x_{T+1}-\sigma^{-1}\sum_{T\ge t}\beta^{T-t}\big(\hat E_t i_T-\hat E_t\pi_{T+1}-E_t r^n_T\big).
\]

Loss: \(W=-E_0\sum\beta^t(\pi_t^2+\alpha x_t^2)\), with \(\alpha=\kappa/7.87\). For the simple-rule tables the source sets \(\beta\to1\), so the loss is \(\mathrm{Var}\,\pi+\alpha\,\mathrm{Var}\,x\).

**Printing issues found** (record only; none changes our implementation):
1. Eq. (4) prints \(\hat E_t\pi_T\) on the left; it must be \(\hat E_t x_T\).
2. The "myopia/level-k" special case prints the IS coefficient as \(\beta+\lambda(1+\beta)\). Section 2 below gives \(\beta+\lambda(1-\beta)\), which equals 1 at \(\lambda=1\) as required.
3. Table 2 writes k-yr AIT as \(-\Psi\sum_{j}\pi_{t-j}\). The printed \(\Psi\) values are coefficients on the **average** \(\frac1{4k}\sum_j\pi_{t-j}\) (Check 1).

## 2. One-period form of the hybrid IS curve (new derivation)

Our solver needs a finite system. Extend the source with **learned rate expectations** as in its Appendix B.1: the current rate is observed by everyone, and for \(T\ge t+1\),
\[
\hat E_t i_T=\lambda_i E_t i_T+(1-\lambda_i)\rho^{T-t}\omega^i_{t-1},\qquad
\omega^i_t=\rho(1-g)\omega^i_{t-1}+\rho g\,i_t .
\]

Write \(c_\rho\equiv\rho/(1-\beta\rho)\) and \(\Delta\omega^z_t\equiv\omega^z_{t-1}-\beta\omega^z_t\). Then:
- Learner terms in (11) collapse via \(\sum_{T\ge t}\beta^{T-t}\rho^{T+1-t}=c_\rho\).
- The rate term is \(i_t+\lambda_i\sum_{T\ge t+1}\beta^{T-t}E_ti_T+(1-\lambda_i)\beta c_\rho\,\omega^i_{t-1}\).

Applying \(Q z_t\equiv z_t-\beta E_t z_{t+1}\) to both sides and using \(E_t\omega_t=\omega_t\) gives

\[
\boxed{
\begin{aligned}
x_t={}&\big[\beta+(1-\beta)\lambda\big]E_tx_{t+1}+(1-\lambda)(1-\beta)c_\rho\,\Delta\omega^x_t\\
&-\sigma^{-1}\Big[i_t-(1-\lambda_i)\beta E_t i_{t+1}+(1-\lambda_i)\beta c_\rho\,\Delta\omega^i_t-\lambda E_t\pi_{t+1}-(1-\lambda)c_\rho\,\Delta\omega^\pi_t-r^n_t\Big]
\end{aligned}}
\]

This form is equivalent to (11) on bounded paths, because quasi-differencing loses only explosive \(\beta^{-t}\) components. Special cases:
- \(\lambda=\lambda_i=1\): the Euler equation.
- \(\lambda_i=1\): the source's eq. (11).
- \(\lambda=0,\lambda_i=1\): the source's adaptive-learning case.

**Check 2.** I solved the Eo–Lie economy with this row under an Eo–Lie rate rule, then evaluated the infinite sums in (11) directly from the solved transition (\(\sum_k\beta^kE_t s_{t+k}=(I-\beta T)^{-1}s_t\)). The residual of (11) at random states is ≤1.4e-14 for \((\lambda,\lambda_i,g,\rho)\in\{(.5,1,.08,.95),(.5,.7,.08,.95),(.3,.5,.05,.9)\}\).

## 3. Mapping to the Eo–Lie economy

| Object | BGR (2025) | Eo–Lie baseline (this repo) | Bridge |
|---|---|---|---|
| IS slope \(\sigma\) | 1 (or 0.5) | \(a=1.4458\) from nonseparable utility | \(\sigma\to a\) |
| PC slope \(\kappa\) | 0.1 | 0.07556 | Eo–Lie value |
| Cost push \(u_t\) | AR(1), \(\rho_u=.5\) | \(q_\theta h_t\), \(\rho_\theta=.64\), \(q_\theta=.02465\) | \(u_t=q_\theta h_t\) (see caveat) |
| Natural rate | AR(1), sd 10× cost push | \(-.1103z_t+.0907g_t\) | Eo–Lie value |
| \(\beta\) | →1 in tables | \(1.04^{-1/4}\) | Eo–Lie value in structure |
| Policy | Target criteria (IT, PLT, k-yr AIT, WAIT …) | Rate rules: current, rolling-window, fading (geometric), with smoothing, floor and shadow-rate options | Keep Eo–Lie rules. Target criteria are Stage C benchmarks only |
| Loss | \(\mathrm{Var}\pi+\alpha\mathrm{Var}x\), quarterly units | \(\mathrm{SD}(400\pi)^2+\mathrm{SD}(100x)^2+.02\,\mathrm{SD}(400i)^2\) | Report both |
| Beliefs | \(\lambda,g,\rho\); rate path rational | Full information rational expectations | Add \(\lambda,\lambda_i,g,\rho_b\) |

**Exact nesting (Check 3).** With \(\lambda=\lambda_i=1\), the enlarged system reproduces the baseline solver's equilibrium graph to ≤1.5e-15 for:
- the current-inflation rule;
- the 12-quarter rolling rule;
- the fading rule (accumulator form, \(\rho=1\), decay .991).

Learner states get zero loadings. The extension is therefore a genuine nested generalization of the verified baseline, not a separate benchmark.

**Caveat: the markup loading.** \(q_\theta\) contains \((1-\alpha\beta\rho_\theta)\) because firms forecast the markup rationally inside the pricing recursion. Following BGR, we treat \(u_t=q_\theta h_t\) as an exogenous cost-push term with that loading held fixed for every \(\lambda\). A fully consistent alternative would need learners' markup forecasts inside the infinite-horizon pricing recursion (BGR App. C.1). Defer it; report as a sensitivity only if Stage E conclusions hinge on markup shocks.

**Determinacy.** Each selected baseline rule has a unique stable equilibrium at every point of \(\lambda,\lambda_i\in\{0,.25,.5,.75,1\}\), with \(g=.08,\rho_b=.95\):
- current: \(\rho=1\), \(k_\pi=.572\), \(k_x=.107\);
- rolling: 13 quarters;
- fading: decay .991.

That is a grid, not a proof. Stage E must recheck determinacy at every evaluated point, and expected stability (E-stability) as a separate property.

## 4. Replication evidence so far (Check 1)

The source's unconstrained Table D1 is reproduced from the printed equations with \(\beta=1\), \(\lambda=.5,g=.08,\rho=.95,\kappa=.1,\rho_u=.5,\alpha=\kappa/7.87\):

| Rule | Ours | Printed |
|---|---|---|
| IT | \(\Psi=11.62\) | 11.6 |
| WAIT | \(\Psi=8.37,\gamma=.523\), −6.61% | 8.4, .52, −6.6% |
| PLT | \(\Psi=9.07\), +6.64% | 9.1, +6.6% |
| 1-yr AIT | +7.68% at printed \(\Psi\) | +7.7% |
| 2-yr AIT | +48.81% at printed \(\Psi\) | +48.8% |
| 5-yr AIT | +96.57% at printed \(\Psi\) | +96.5% |

**Discrepancy.** For the 2- and 5-year averages, the printed coefficients are not optimal within the rule family.
- A wider search gives +29.7% for the 2-year average (\(\Psi\approx56.7\)).
- It gives ≤+75.4% for the 5-year average, still falling at the search bound \(\Psi=80\).

The source's qualitative ranking survives: arithmetic averages lose to IT and to geometric averages. The printed size of the arithmetic-average penalty is overstated. This matters because the source uses these rows to argue against Eo–Lie-style rolling averages.

Not yet reproduced: Table D1 pre-emptive and WAXT rows, Table D2 grid, imperfect-information Tables 3–4, and the ZLB results (which use the PROMES toolbox).

## 5. Where communication enters: three separate parameters

| Parameter | Meaning in the model | What it is **not** |
|---|---|---|
| \(\lambda_i\) | Weight on the announced/model-consistent rate path in rate expectations: **receiving and believing the path**. | A measured share of people who read the statement |
| \(\lambda\) | Weight on model-consistent \(\pi,x\) forecasts: **understanding the general-equilibrium implications** of policy, including its memory. | Literacy or attention measured from text |
| \(h\) (existing `credibility.py`) | Hazard that the whole regime is abandoned: **trust in the regime's survival**. | Estimated Fed credibility |
| \(g,\rho_b\) | How fast, and how persistently, non-model-consistent agents extrapolate outcomes. | — |

Two consequences matter for the project's question:
1. In BGR, learners' \(\pi,x\) forecasts ignore the policy rule. A rule's **memory** therefore reaches them only through realized outcomes and, if \(\lambda_i=1\), through the rate path they are told. That is the precise sense in which "people must understand the memory": \(\lambda\) scales the make-up channel; \(\lambda_i\) scales the rate-path channel.
2. Appendix B.1 already yields a communication threshold. With learned rate expectations and \(\beta\to1\), a bounded rate path implementing a target exists only if \(g<\tfrac{1+\rho}{\rho}\Lambda(\lambda)\) (B2), and a higher believing share relaxes the bound. Our Stage E analogue is the region of \((\lambda,\lambda_i,g)\) where each memory rule stays determinate and keeps its ranking.

Text can measure *what was explained*: explicit rate-path guidance, conditionality and timing (the object of \(\lambda_i\)), and mechanism or make-up explanation (the object of \(\lambda\)). It cannot measure the parameters. Stage D must use survey or experimental evidence or declared ranges.

## 6. What the two literatures say about each other

- BGR (Sections 3.2, 5) argue that geometric weights approximate optimal policy and arithmetic windows (citing Eo and Lie 2020) do not. Our baseline independently found fading memory beating the rolling window (−16.07% vs −13.78%). That agreement is useful external validation.
- Our selected fading rule is much longer-lived than BGR's optima (decay .991 with full rate persistence, versus BGR's \(\gamma\) of .52–.94 in target-criterion form). These objects differ: an instrument rule with integral action versus a target criterion. Do not compare their decay numbers directly. A Stage C task is to map one onto the other through implied output-gap/inflation weights.
- BGR hold rate-path communication at its best case. Our credibility extension holds belief formation at its best case (rational) and varies regime survival. The joint model varies both, which is the project's contribution.

## 7. Next steps (Stages C/D/E entry points)

1. **Get approval to download** the PDF, read-me and the 1.77 GB supplementary zip. Record SHA-256 in `data/communication/sources/`. Read the read-me first to see whether a smaller subset suffices.
2. Move `hybrid_system` into `src/communication_beliefs/model.py` with tests (nesting, the eq. (11) residual, the D1 rows). Extend pyproject package discovery and lint/type scope.
3. Reproduce Table D2 (λ×g grid) and Table 3 (imperfect information) as the published-benchmark gate.
4. Stage E, first frozen gains, then retuned:
   - The current/rolling/fading ranking over \((\lambda,\lambda_i,g)\);
   - Then add abandonment \(h\) through the existing branch solver. This needs learner states inherited at the switch.
