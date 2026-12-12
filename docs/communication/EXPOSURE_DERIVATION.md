# What must be communicated about memory duration?

## Exact conditional result

At date 0 the current rate i_0 and memory m_0 are observed. Hold all future inflation gaps and output gaps at zero to isolate the memory component. A reader who knows the policy coefficients rho and k but assigns memory retention d predicts

m_t = d^t m_0,
i_t = rho i_(t-1) + k d^t m_0, t >= 1.

The discounted future-rate path attributable to memory, per unit k*m_0, is

K(rho,d) = sum_(t>=1) beta^t sum_(j=1)^t rho^(t-j) d^j
         = beta*d / [(1-beta*rho)(1-beta*d)].

Proof: swap absolutely convergent geometric sums (beta<1, rho,d<=1). For rho=d, the inner sum is t*d^t; the closed form remains valid. For d=0 the future memory contribution vanishes. All formulas use model units; an arbitrary annualized pp measure must be divided by 400 before entering the spending equation.

Uncertainty d in [d_L,d_U] implies the exact interval [K(rho,d_L),K(rho,d_U)], since dK/dd = beta/[(1-beta*rho)(1-beta*d)^2] > 0. For a negative m_0, the associated rate interval reverses endpoints. A known history effect has a known sign without an identified duration or size.

Holding the other components of the paper's infinite-horizon IS equation fixed, the corresponding difference in its rate contribution is -k*m_0*(K(rho,d_U)-K(rho,d_L))/a. This is a partial-equilibrium accounting decomposition, not the total change in output. In equilibrium income, inflation, and the memory stock also change. We do not equate LLM accuracy or disagreement with probabilities on d.

A worked example that only identifies the sign of makeup cannot identify d. Two numerical state comparisons with sufficient variation can in principle identify coefficients; wording alone need not do so. A finite-horizon exposure is computed by direct recurrence and reported at 20, 40 and 80 quarters to expose the importance of the infinite tail. Full rate persistence amplifies exposure but the expression is finite because beta<1.

## Separate equilibrium exercise

To determine whether duration also matters after economic feedback, retain rho,k_pi,k_x from the already selected full-information fading policy and solve the published economy separately for each stated d. This is a fixed-coefficient sensitivity experiment, not retuning, not an economy in which people disagree, and not evidence that a wording change causes the outcomes. Include the no-memory endpoint as an explicitly different rule, report instability and the common rate-volatility cap, and compare with the existing separately optimized current-inflation rule. Qualitative memory language admits many of these designs; the language does not establish that each is an actual Fed policy.

Validation: compare the closed form to 10,000-quarter direct sums, test limits and monotonicity, and check each GE solution's residual. A second finite-horizon formula in tests uses the double sum directly rather than the production recurrence.
