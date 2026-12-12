"""Independently reconstruct preference scores from long impulse paths."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from eolie.memory_design import solve_record
from eolie.model import impulse_responses

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    rows = pd.read_csv(ROOT / "results/eolie_objective_retuned.csv")
    errors = []
    for _, row in rows.iterrows():
        sol = solve_record(row.to_dict())
        irf = impulse_responses(sol, 2000)*np.array([400., 100., 400.])[None, :, None]
        variances = np.sum(irf**2, axis=(0, 2))
        direct_loss = float(variances @ np.array([1., row.output_weight, row.rate_weight]))
        markup = irf[:, :, 2]
        energies = np.sum(markup**2, axis=0)
        negative_area = float(-np.minimum(markup[:, 1], 0).sum())
        errors.append({
            "kind": row.kind, "output_weight": row.output_weight, "rate_weight": row.rate_weight,
            "loss_error": abs(direct_loss-row.loss),
            "variance_error": float(np.max(abs(variances-np.array([
                row.inflation_sd, row.output_gap_sd, row.rate_sd])**2))),
            "markup_energy_error": float(np.max(abs(energies-np.array([
                row.markup_inflation_energy, row.markup_output_energy, row.markup_rate_energy])))),
            "negative_area_error": abs(negative_area-row.cumulative_negative_gap_pp_quarters),
            "signed_area_error": abs(float(markup[:, 1].sum())-row.cumulative_signed_gap_pp_quarters),
            "variance_cap_excess": max(float(np.sqrt(variances[2])-row.rate_sd_cap), 0),
        })
    maxima = {key: max(r[key] for r in errors) for key in errors[0]
              if key.endswith("error") or key.endswith("excess")}
    assert max(maxima.values()) < 1e-7, maxima
    source = json.loads((ROOT / "results/eolie_memory_design_selected.json").read_text())
    energies = {}
    for row in source["practical_selected"]:
        irf = impulse_responses(solve_record(row), 2000)[:, :, 2]*[400., 100., 400.]
        energies[row["kind"]] = np.sum(irf**2, axis=0)
    diff = energies["geometric"]-energies["rolling"]
    threshold = float(-(diff[0]+.02*diff[2])/diff[1])
    assert float(diff @ [1., threshold-.1, .02]) < 0
    assert float(diff @ [1., threshold+.1, .02]) > 0
    summary = {"method": "Fresh equilibria; 2000-quarter direct squared impulse sums for all three independent source innovations. No objective-module score or cumulative helper used.",
               "policies_checked": len(rows), "maximum_errors": maxima,
               "markup_fading_rolling_crossing": threshold,
               "ranking_checks": "Direct scores switch on either side of the computed threshold.",
               "cases": errors}
    (ROOT / "results/eolie_objective_independent_audit.json").write_text(
        json.dumps(summary, indent=2)+"\n")
    print(json.dumps({"policies_checked": len(rows), "maximum_errors": maxima,
                      "markup_crossing": threshold}, indent=2))


if __name__ == "__main__":
    main()
