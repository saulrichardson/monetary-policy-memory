# E4 floor episodes: do the solutions exist, and are they unique?

Code: `src/communication_beliefs/existence.py` (tests: `tests/communication/test_existence.py`).
Outputs: `e4_existence_gain0.08.csv` (the E2-retuned rules, 180 cases) and
`e4_baseline_existence_gain0.08.csv` (the frozen baseline rules, 66 cases).

## What was checked

E4 found floor episodes by iterating on the set of binding quarters. That iteration
can stop at one solution, miss others, or cycle without converging. Following Holden
(2023), the rate path is written as `q + M y` with `y ≥ 0` news shocks in the rate
equation, so a floor equilibrium is a solution of a linear complementarity problem.
A mixed-integer program then answers two questions for each case, over a 120-quarter
window and with any number of binding spells:

- **Existence:** HiGHS maximizes a scaling `α`; `α* > 0` if and only if an equilibrium
  exists.
- **Uniqueness:** after each solution is found, a no-good cut on its binding pattern is
  added. If the cut problem is infeasible, no other pattern exists in the window.

Each pattern the program finds is re-solved by the stacked engine and checked for
consistency, a residual below 1e-8, and no re-binding after the window. A timed-out
search (120 s) is reported as *inconclusive*, never as "no equilibrium".

## Results

| Inheritance | Cases | Unique | Multiple | Uniqueness inconclusive | No equilibrium |
|---|---:|---:|---:|---:|---:|
| Retuned rules, shadow | 90 | 83 | 0 | 0 | 7 |
| Retuned rules, actual | 90 | 36 | 10 | 28 | 16 |
| Baseline rules, shadow | 33 | 33 | 0 | 0 | 0 |
| Baseline rules, actual | 33 | 17 | 2 | 6 | 8 |

1. **The non-converging cases have no floor equilibrium at all.**
   - In all 31 cases where the E4 iteration cycled (23 retuned, 8 baseline), the
     program proves `α* = 0`: no rate path with any number or length of binding
     spells satisfies the model.
   - Three of these cases were rechecked by hand: (0.8, 1) current/actual,
     (0.4, 0.4) fading/shadow and (0.6, 0.6) fading/actual. The result held for
     windows of 60, 120 and 150 quarters and big-M bounds of 20, 100 and 1000. At 1e4
     the fixed-α problem was infeasible.
   - So E4's "no solution" entries are a property of the model at those beliefs, not
     a failure of the algorithm.
   - The shocks are not extreme: at (λ, λᵢ) = (0.8, 1), current rule, actual
     inheritance, the unconstrained rate path bottoms out only 1.4 pp below the floor.
     The non-existence comes from how floor news at one date moves rates at other
     dates (the off-diagonal structure of M).
2. **Every converged case has an equilibrium, and the iteration's solution is one of
   them.** In every converged case the program's first solution matches the
   iteration's binding set.
3. **Under shadow inheritance every converged case is unique (116 of 116).**
4. **Under actual inheritance, uniqueness often fails or cannot be proven.**
   - **Second equilibrium found (12 cases):** each has a second equilibrium verified
     by the engine.
   - **Inconclusive (34 cases):** the uniqueness proof timed out. In one of these
     (retuned rolling rule, (0.7, 1), depth 8) the program did find a second
     pattern, but it fails the engine check, so it is not counted as an equilibrium.
   - Every case with a second equilibrium is a deep shock (depth 6 or 8) at
     λ between 0.5 and 0.8, with λᵢ = 1 or 0.8.
   - In every such case the second equilibrium has the longer floor spell: 17–36
     quarters, against 3–22 for the iteration's solution. Its loss is 3.8 to 272
     times larger.
   - The iteration, which starts from the unconstrained binding set and adds
     quarters, always lands on the short-spell equilibrium.

## What this means for E4's conclusions

- **The shadow-inheritance comparisons stand as they are:** the solutions exist,
  are unique, and are verified.
- **The actual-inheritance comparisons are conditional on the short-spell
  equilibrium.** The ranking of rules can change in the long-spell one. At
  (0.6, 1), depth 8, the short-spell losses are current 414, rolling 222, fading 302.
  The long-spell losses are current 1650, rolling 3786, fading 2450, which reverses
  the order.
- E4 therefore reports the actual-inheritance results with this equilibrium
  selection stated, and does not claim the ranking holds in every equilibrium.
- **Not covered:**
  - The E5 belief-tree episodes. Their branches are separate LCPs that this program
    does not handle.
  - Patterns that bind beyond 120 quarters. Within the window the program is complete;
    the engine check rules out re-binding after the window only for the solutions it
    found.
