# What Must the Public Know About Monetary Policy’s Memory?

**Saul Richardson · December 2026**

[Read the paper (PDF)](paper/paper.pdf) · [Replication guide](REPRODUCING.md) · [Data sources](DATA_AND_LICENSES.md) · [Citation](CITATION.cff)

If inflation falls short of target for a year, how long should a central bank keep that shortfall on its books? A promise to make up the difference later can change spending today. Its effect depends on what people expect the bank to do and how much the announcement actually tells them.

I compare two optimized interest-rate rules. Both carry forward the previous rate. One also keeps a fading tally of past inflation misses. I then ask whether public statements give a reader enough information to reconstruct that tally.

![Responses of inflation, output and interest rates to the same markup shock under three sets of expectations](figures/communication/impulse_responses.png)

*Each column shows the same shock under different beliefs. On the left, people anticipate future policy. Inflation rises less under the fading rule even though the bank barely moves its rate on impact.*

## Findings

- With full information, tracking past misses reduces model loss from **11.24 to 9.34**. The gain is **16.9%**, with a middle 90% range of **8.4–20.7%** across 300 structural parameter draws.
- Greater confidence in the future rate path can improve both policies while eliminating the advantage of the tally. The simpler rule catches up.
- Holding the other coefficients fixed, the ranking changes at a quarterly retention factor of **0.619**. When the horizon is omitted from controlled announcements, **55 of 96** comparisons have no unique answer.

The historical test covers 2008–2026. At four quarters the model beats persistence for inflation (2.73 versus 3.70 percentage points RMSE) and loses for rates (2.00 versus 1.32). The policy comparisons are counterfactuals within the model.

## Reproduce

Install [uv](https://docs.astral.sh/uv/) and Git. The project pins Python 3.13.

~~~sh
git clone https://github.com/saulrichardson/monetary-policy-memory.git
cd monetary-policy-memory
uv sync --locked
uv run --locked python scripts/reproduce.py
~~~

The default run tests the code, solves 403 saved policy designs again, scores archived language-model outputs, checks historical forecasts and regenerates figures. It works offline after installation and needs no API keys. The survey table uses archived aggregate scores. [Raw survey replication and longer searches](REPRODUCING.md) are separate.

~~~sh
# Retune both belief grids and repeat the 600 structural draws
uv run --locked python scripts/reproduce.py --full

# Rebuild the PDF from the results with TeX Live and latexmk
uv run --locked python scripts/build_paper.py
~~~

## From the paper to the code

| Question | Implementation | Results |
|---|---|---|
| How do beliefs enter the economy? | [Equilibrium solver](src/communication_beliefs/model.py) | [Derivation](docs/communication/BGR_DERIVATION.md) |
| When does memory help? | [Paired optimization](src/communication_beliefs/bounds.py) | [Policy surface](results/communication/e6_belief_surface_gain0.08.csv) |
| How sensitive is the result? | [Parameter draws](scripts/communication_structural_uncertainty.py) | [Structural results](results/communication/structural_uncertainty.csv) |
| What if the bank abandons the rule? | [Credibility](src/communication_beliefs/doubt.py) | [Thresholds](results/communication/e3_breakeven_hazard.csv) |
| What changes at zero? | [Floor experiments](src/communication_beliefs/regions.py) | [Recession sweep](results/communication/e7_depth_sweep_gain0.08.csv) |
| What can a reader infer? | [Controlled replay](scripts/reproduce_interpretation.py) | [Scoring protocol](docs/communication/INTERPRETATION_PROTOCOL.md) |
| What did the Fed say? | [Statement analysis](src/communication_beliefs/text_validation.py) | [Historical evidence](results/communication/text/) |
| How well does the model forecast? | [Held-out scoring](scripts/communication_heldout_validation.py) | [Forecast errors](results/communication/heldout_validation.csv) |

The [MIT license](LICENSE) covers original software. The paper and third-party inputs retain their respective rights. Please cite the paper and the original sources for any data you reuse.
