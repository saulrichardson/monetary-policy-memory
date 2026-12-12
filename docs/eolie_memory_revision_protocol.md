# Memory-design revision: comparison and interpretation rules

December 2, 2026. This protocol is written before the new extension results are inspected.

## Question

When does explicit inflation memory improve stabilization beyond an optimized gradual-adjustment rule, and how do its benefits depend on preserving forgone accommodation at the rate floor and on the disturbances hitting the economy?

## Comparisons

1. Retain the published private economy and the common objective. Let rolling length and geometric decay vary as well as rate inertia and response gains. Include current inflation as the zero-memory nested case. Check finite-inertia and exact increment policies. Inspect boundary solutions and expand plausible domains before calling a design selected. Numerical search gives evidence within the declared families, not a theorem of global optimality.
2. Compare actual-rate and shadow-rate inheritance under the same fixed unconstrained-selected policies and identical natural-rate disturbance paths. They coincide without a binding floor. With a floor, they represent different commitments: the shadow policy records desired cuts that could not be implemented. Report absolute losses, paired unconstrained losses, floor duration, and rate/real-rate/price-level paths. Check a dense size-persistence grid, retain failures, and distinguish negligible loss differences from material rankings.
3. Examine both shock composition at comparable overall scale and spending-shock amplitude under a fixed absolute rate cap. Keep these experiments separate. Recompute structural coefficients when persistence changes. If estimating relative shock sizes, keep historical baseline policy separate from optimized counterfactual policies; check parameter recovery and likelihood sensitivity before interpreting estimates. Fit using the declared training sample and preserve held-out observations for evaluation.
4. Vary the permitted rate volatility and retune every family. Report absolute objective values as well as relative gains. Do not assume relative gains are monotone in the cap.

## Reporting

The main manuscript will emphasize results that change the economic answer. Already computed cumulative output gaps and rate-change volatility will be made explicit. Cumulative gaps are not automatically a standard sacrifice ratio. Expected-path decompositions are equilibrium accounting, not independent causal interventions holding expectations fixed.

The earlier historical floor test remains a baseline diagnostic, with its negative result preserved. A positive long-run rate anchor does not mathematically rule out initial negative projections. Testing optimized counterfactual policy against actual historical rates is not itself validation of its causal benefits. Evidence about plausible disturbances will be connected directly to the policy comparison where identification supports doing so.

All new numerical claims require machine-readable results, reproducible code, checks of economic identities or independent reconstruction, and reviewed figures. Prior versions are preserved for provenance; their framing and ordering do not constrain the new paper.
