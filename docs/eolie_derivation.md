# Independent first-order derivation of the Eo–Lie model

Derived December 1, 2026 from the accepted Eo and Lie (2020), *Average inflation targeting and interest-rate smoothing*, and Appendix A of its referenced detailed model, Eo and Lie, *The Role of Inflation Target Adjustment in Stabilization Policy*. This note documents the actual nonseparable household and source-specific pricing equations. It is not a generic New Keynesian substitution.

## Sources and conventions

- AIT accepted manuscript: https://www.dropbox.com/scl/fi/5k5rw67mxa2fjr0zxk2nk/EoLie_AIT_202001_EL.pdf?rlkey=npyz87sqmvsezpw6ogtp198tl&dl=1 . Utility, calibration and policy are on physical pages 4–5; Table 2 is on physical page 9.
- Detailed model, May 2019 draft with appendices: https://www.dropbox.com/s/a46mwwde3hwjiyi/Eo_Lie_201905draft_all.pdf?dl=1 . Appendix A, physical pages 42–46, gives the household conditions, a global labor market, pricing recursions and flexible-price output explicitly.
- Published DOI links: https://doi.org/10.1016/j.econlet.2020.109005 and https://doi.org/10.1111/jmcb.12688 .

All lowercase variables below are natural-log deviations from a deterministic steady state, in decimal units, at quarterly frequency. Write \(z_t\) for productivity's log deviation, \(g_t=\log(G_t/\bar G)\), and \(h_t=\log(\theta_t/\bar\theta)\) for the net-markup disturbance. The markup level is \(1+\theta\), and the demand elasticity is \(\eta^d=1+1/\theta\). To avoid confusing this elasticity with a labor ratio, the latter is denoted \(e_N\).

The discount factor is \(\beta=1.04^{-1/4}\), not an assumed annual discount applied each quarter. Inflation and the gross policy rate appear as log deviations \(\pi_t=\log(\Pi_t/\bar\Pi)\) and \(i_t=\log(R_t/\bar R)\). The source has \(\bar\Pi=1\) and \(\bar R=1/\beta\).

## 1. Household conditions and steady state

The utility is

\[
U(C,N)=\frac{[C(1-N)^\gamma]^{1-\sigma}-1}{1-\sigma}.
\]

Thus marginal utility and labor supply are

\[
\Lambda_t=C_t^{-\sigma}(1-N_t)^{\gamma(1-\sigma)},
\qquad w_t=\frac{\gamma C_t}{1-N_t},
\]

where \(w_t\) in this levels equation is the real wage. The bond Euler condition is

\[
\Lambda_t=\beta R_t E_t\left(\frac{\Lambda_{t+1}}{\Pi_{t+1}}\right).
\]

In the symmetric zero-inflation steady state, marginal cost is \(\bar m=1/(1+\bar\theta)\), price dispersion is one, productivity is one, and \(\bar Y=\bar N\). If \(s=\bar G/\bar Y\), labor supply and marginal cost imply

\[
\bar N=\frac{1}{1+\gamma(1-s)(1+\bar\theta)},
\qquad e_N=\frac{\bar N}{1-\bar N}.
\]

With the source's \(\gamma=3.86\), \(s=.17\) and \(\bar\theta=.25\), these are \(\bar N=.1998101803\) and \(e_N=.2497034771\). Using exactly .2 instead is a small calibration perturbation, not the literal printed calibration.

## 2. Resource constraint, marginal cost and natural output

First-order price dispersion is zero around this steady state. Consequently,

\[
c_t=\frac{y_t-sg_t}{1-s},\qquad n_t=y_t-z_t.
\]

The log real-wage condition gives \(w_t=c_t+e_N n_t\), and marginal cost is therefore

\[
mc_t=A y_t-\frac{s}{1-s}g_t-(1+e_N)z_t,
\qquad A=\frac{1}{1-s}+e_N.
\]

The source defines natural output using flexible prices and **constant markup**. Its exact levels expression, detailed Appendix A.15, is

\[
Y_t^*=\frac{\bar m z_t^{\mathrm{level}}+\gamma G_t}{\gamma+\bar m}.
\]

Its log linearization is

\[
y_t^*=b_z z_t+b_g g_t,
\quad b_z=\frac{1+e_N}{A},\quad b_g=\frac{s/(1-s)}{A}.
\]

The output gap is \(x_t=y_t-y_t^*\), so \(mc_t=A x_t\). A markup disturbance does not enter this reference output; replacing it with flexible output under a varying markup changes the model and the reported gap.

## 3. Demand equation under nonseparable utility

Let \(\mu_t\) denote the log deviation of marginal utility. Its linearization is

\[
\mu_t=-\sigma c_t+\gamma(\sigma-1)e_N n_t
      =-a y_t+b_g^\mu g_t+b_z^\mu z_t,
\]

where

\[
a=\frac{\sigma}{1-s}-\gamma(\sigma-1)e_N,
\quad b_g^\mu=\frac{\sigma s}{1-s},
\quad b_z^\mu=-\gamma(\sigma-1)e_N.
\]

After substituting natural output,

\[
\mu_t=-a x_t+v_z z_t+v_g g_t,
\quad v_j=b_j^\mu-a b_j.
\]

The Euler equation \(\mu_t=E_t\mu_{t+1}+i_t-E_t\pi_{t+1}\) becomes

\[
x_t=E_tx_{t+1}-\frac{1}{a}\left(i_t-E_t\pi_{t+1}-r_t^n\right),
\]

\[
r_t^n=v_z(1-\rho_z)z_t+v_g(1-\rho_g)g_t.
\]

Here \(\rho_z\) and \(\rho_g\) are shock persistences. At the source calibration, \(a=1.4457831325\), \(v_z=-2.2060499509\), \(v_g=.2060499509\), so

\[
r_t^n=-.11030249754 z_t+.09066197839 g_t.
\]

This coefficient is derived from nonseparable utility. Substituting a generic demand slope \(1/\sigma\) changes the model.

## 4. Source-specific Calvo pricing and markup loading

The detailed source explicitly states that the labor market is global. There is no firm-specific labor-supply adjustment in the Phillips slope. Let \(\alpha\) be the Calvo non-adjustment probability. Appendix A.8–A.11 place the **current** desired markup outside the pricing recursions:

\[
\widetilde p_t=(1+\theta_t)\frac{K_{1t}}{K_{2t}},
\]

\[
K_{1t}=\Lambda_tY_t mc_t^{\mathrm{level}}+
\alpha\beta E_t[\Pi_{t+1}^{\eta_t^d}K_{1,t+1}],
\]

\[
K_{2t}=\Lambda_tY_t+
\alpha\beta E_t[\Pi_{t+1}^{\eta_t^d-1}K_{2,t+1}],
\]

\[
1=(1-\alpha)\widetilde p_t^{1-\eta_t^d}
 +\alpha\Pi_t^{\eta_t^d-1}.
\]

Steady inflation is one, so variation in the exponents contributes no first-order term. If \(d_t=k_{1t}-k_{2t}\) is the log difference of the two pricing auxiliary variables and \(p_t\) is the log reset-price deviation, then

\[
d_t=(1-\alpha\beta)mc_t+\alpha\beta E_t(d_{t+1}+\pi_{t+1}),
\]

\[
p_t=\frac{\bar\theta}{1+\bar\theta}h_t+d_t,
\qquad p_t=\frac{\alpha}{1-\alpha}\pi_t.
\]

Using \(E_th_{t+1}=\rho_\theta h_t\) and eliminating \(d_t,p_t\) gives

\[
\pi_t=\beta E_t\pi_{t+1}+\kappa x_t+q_\theta h_t,
\]

\[
\kappa=\frac{(1-\alpha)(1-\alpha\beta)}{\alpha}A,
\qquad
q_\theta=\frac{1-\alpha}{\alpha}(1-\alpha\beta\rho_\theta)
          \frac{\bar\theta}{1+\bar\theta}.
\]

At the source calibration, \(\kappa=.07556457029\) and \(q_\theta=.02464978596\). The persistence factor in the second coefficient matters. A conventional shortcut replacing \(1-\alpha\beta\rho_\theta\) by \(1-\alpha\beta\) gives \(.01039029057\), substantially underpredicting source inflation volatility.

There are source-text inconsistencies worth preserving in the technical record. Detailed-paper footnote 9 prints a markup loading using \(1/(\bar\eta^d-1)\) times a variable labeled as the markup shock; the actual nonlinear derivative with respect to **log net markup** is \(\bar\theta/(1+\bar\theta)\). The former coefficient applies to minus the elasticity's log deviation, which is a different normalization. Its main text also quotes a Phillips slope .084, whereas its printed formula and calibration give .07556. The implementation follows the nonlinear conditions and the stated log-net-markup process. It does not tune these coefficients to the target table.

## 5. Policy and shocks

The source's policy is

\[
i_t=\rho i_{t-1}+(1-\rho)
 \left[\phi_\pi\frac1H\sum_{j=0}^{H-1}\pi_{t-j}+\phi_x x_t\right].
\]

Use \(\phi_\pi=1.5,\phi_x=.5\) directly in these quarterly log units. In a display equation written with annualized rate and inflation deviations, the output coefficient becomes \(4\phi_x\); dividing the internal coefficient by four would be a different policy.

The independent state innovations have the following quarterly log-fraction standard deviations:

| Process | AR coefficient | Innovation SD |
|---|---:|---:|
| Productivity \(z\) | .95 | .007 |
| Spending \(g\) | .56 | .224 |
| Net markup \(h\) | .64 | .115 |

The source table displays \(400\,\mathrm{SD}(\pi)\), \(100\,\mathrm{SD}(x)\), and \(400\,\mathrm{SD}(i)\). Its quadratic losses use those displayed units. Rate-level variation and rate-change variation are different quantities.

## 6. What the independent checks establish

`source_math_checks.py` complex-step differentiates the nonlinear household/resource/natural-output equations. The largest discrepancy from the implementation's coefficients is **6.7e-16**. It independently differentiates the four pricing recursions and eliminates their auxiliary variables; the reset-price ratio and markup loading agree to reported floating-point precision.

The first-order model is close to, but does not exactly reproduce, all twelve printed Table 2 standard deviations:

| Rule | Source inflation / gap / rate | First-order implementation |
|---|---|---|
| CIT, smoothing .8 | 3.24 / 2.37 / 3.15 | 3.25981 / 2.36903 / 3.13269 |
| 12-quarter AIT, smoothing .8 | 3.02 / 2.43 / 2.37 | 3.03978 / 2.43436 / 2.35341 |
| CIT, no smoothing | 3.77 / 2.03 / 7.11 | 3.79608 / 2.03475 / 7.05812 |
| 12-quarter AIT, no smoothing | 3.14 / 2.21 / 4.72 | 3.15232 / 2.21636 / 4.67724 |

The maximum absolute SD discrepancy is **.05188 percentage point**, and the maximum relative discrepancy is **.9059%**. The source describes a second-order model solution for its welfare analysis but does not explicitly state that Table 2's standard deviations use only its first-order solution. The original numerical convention remains unresolved; second-order effects are a possible explanation, not an established one.

Using beta=.99 or forcing steady labor to exactly .2 does not resolve the discrepancy. A diagnostic allowing only printed shock-persistence and innovation-SD rounding intervals reduces the maximum SD discrepancy to .02349 point, still outside the table's rounding precision. Therefore rounding has **not** explained the difference. That fit is not adopted in the primary model and is not independent validation.

The correct description is a **close first-order reproduction with an explicit unresolved numerical difference**. The separate second-order consumption-equivalent Ramsey welfare costs have not been replicated.

## 7. Exact memory identities useful for the investigation

For an inflation-only policy, the rate-smoothing kernel is geometric. Its normalized mean lag is \(\rho/(1-\rho)\). Adding an H-quarter rolling average convolves that kernel with uniform weights and adds \((H-1)/2\) to the mean lag. A normalized geometric average with decay \(\delta\) has mean lag \(\delta/(1-\delta)\); matching it to a 12-quarter rolling average requires \(\delta=11/13\).

A stronger verification identity follows for geometric averaging and **zero output-gap feedback**. Its full inflation-response transfer function is

\[
K(L)=\phi_\pi\frac{(1-\rho)(1-\delta)}{(1-\rho L)(1-\delta L)}.
\]

This is exactly unchanged when \(\rho\) and \(\delta\) are swapped. Under the same shocks, consistent inherited histories, and a unique bounded equilibrium, the entire inflation/output/rate response must therefore be unchanged. Three tested pairs, (.2,.8), (.8,11/13), and (.4,.7), agree over 160-quarter impulse responses within **3.9e-17** in internal log units. Stationary moments also agree to roundoff.

With nonzero output-gap feedback, the rate-smoothing parameter also filters the output term while the inflation-average decay does not. That breaks the symmetry. The identity is therefore a precise test and a mechanism illustration, not a claim that all policies with equal average memory are equivalent.
