"""E7: floor episodes at the Stage D evidence regions.

E6 read the stationary (λ, λᵢ) surface over regions declared in advance. This
module asks whether that readout survives a rate-floor recession, where memory
is meant to matter most. At every grid point inside a declared region it scores
three rules on the E4 floor episodes (natural-rate declines of 6 and 8 pp,
actual and shadow-rate inheritance):

- ``current``: the current-inflation rule retuned at that point (E6);
- ``fading``: the fading-memory rule retuned at that point (E6);
- ``fading (RE design)``: the fading rule tuned at λ = λᵢ = 1, held fixed. This
  is the rule a central bank would choose if it assumed rational expectations.

Every case gets the E4 iteration and the mixed-integer existence and uniqueness
search from :mod:`communication_beliefs.existence`. The 10% screen on |gap| or
|π| from E4 is recorded as a flag, not used to drop cases.

Run: ``uv run python -m communication_beliefs.regions``.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import numpy as np
import pandas as pd

from .bounds import REGIONS
from .episodes import HybridFloorEngine, _rule, metrics
from .existence import lcp_search, spells
from .experiments import OUT
from .model import Beliefs, Rule

DEPTHS = (6.0, 8.0)
SCREEN = 10.0  # E4's screen on max |gap| or |pi| (pp)


def region_points() -> list[tuple[float, float, str]]:
    """Grid points inside each declared region; a point in two regions is listed once."""
    grid = np.round(np.linspace(0.0, 1.0, 11), 2)
    seen: dict[tuple[float, float], list[str]] = {}
    for name, box in REGIONS.items():
        for lam in grid:
            for lam_i in grid:
                if box["lam"][0] <= lam <= box["lam"][1] and box["lam_i"][0] <= lam_i <= box["lam_i"][1]:
                    seen.setdefault((float(lam), float(lam_i)), []).append(name)
    return [(a, b, " | ".join(n)) for (a, b), n in sorted(seen.items())]


def _search(eng: HybridFloorEngine, depth: float, time_limit: float,
            known: np.ndarray | None) -> dict[str, Any]:
    """Mixed-integer existence/uniqueness search and losses of verified equilibria."""
    res = lcp_search(eng, depth, time_limit=time_limit, known=known)
    rec: dict[str, Any] = {"alpha": res.alpha, "existence": res.existence,
                           "uniqueness": res.uniqueness,
                           "n_equilibria_found": len(res.solutions),
                           "n_verified": int(sum(res.verified)), "bound_hit": res.bound_hit}
    for j, (mask, ok) in enumerate(zip(res.solutions, res.verified, strict=True)):
        rec[f"eq{j}_spells"] = str(spells(mask))
        rec[f"eq{j}_verified"] = ok
        if ok:
            rec[f"eq{j}_loss"] = metrics(eng.solve_mask(depth, mask))["loss"]
    return rec


def _iterate(eng: HybridFloorEngine, depth: float) -> tuple[dict[str, Any], np.ndarray | None]:
    it = eng.solve(depth)
    rec: dict[str, Any] = {"status": it.status, **it.diagnostics}
    if it.status == "converged":
        m = metrics(it)
        rec.update(m)
        rec["screen_fail"] = max(m["max_abs_gap"], m["max_abs_inflation"]) > SCREEN
        return rec, it.binding
    return rec, None


def _case(eng: HybridFloorEngine, depth: float, time_limit: float) -> dict[str, Any]:
    """Iteration plus search in this process (used by tests)."""
    rec, known = _iterate(eng, depth)
    rec.update(_search(eng, depth, time_limit, known))
    return rec


def _worker(spec: dict[str, Any], out: Any) -> None:
    """Child process: rebuild the engine and run the search for one case."""
    eng = HybridFloorEngine(Beliefs(spec["lam"], spec["lam_i"], spec["gain"], 0.95),
                            Rule(**spec["rule"]), spec["persistence"], spec["inheritance"])
    out.put((spec["key"], _search(eng, spec["depth"], spec["time_limit"], spec["known"])))


def _run_searches(specs: list[dict[str, Any]], workers: int, wall: float) -> dict[str, dict]:
    """Run searches in separate processes, killing any that exceed ``wall`` seconds.

    HiGHS can stall inside a primal heuristic (RENS) without checking its own
    time limit. A killed search is recorded as inconclusive, never as absence.
    """
    import multiprocessing as mp
    import queue
    import time

    ctx = mp.get_context("spawn")
    out = ctx.Queue()
    pending, running, results = list(specs), {}, {}
    while pending or running:
        while pending and len(running) < workers:
            spec = pending.pop(0)
            proc = ctx.Process(target=_worker, args=(spec, out), daemon=True)
            proc.start()
            running[spec["key"]] = (proc, time.monotonic())
        try:
            key, rec = out.get(timeout=1.0)
            results[key] = rec
            proc, _ = running.pop(key)
            proc.join()
        except queue.Empty:
            pass
        now = time.monotonic()
        for key, (proc, t0) in list(running.items()):
            if key in results:
                continue
            if now - t0 > wall or (not proc.is_alive() and proc.exitcode not in (0, None)):
                proc.kill()
                proc.join()
                results[key] = {"existence": "inconclusive", "uniqueness": "inconclusive",
                                "solver_killed": True, "solver_exitcode": proc.exitcode}
                running.pop(key)
    return results


def run_e7(gain: float, time_limit: float = 60.0, persistence: float = 0.95,
           workers: int = 6) -> pd.DataFrame:
    import json

    surf = pd.read_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv")
    ok = surf[surf.feasible.astype(bool)]
    re_row = ok[(ok.lam == 1.0) & (ok.lam_i == 1.0) & (ok.rule == "fading")].iloc[0]
    part = OUT / f"e7_region_episodes_gain{gain:.2f}.partial.jsonl"
    done = {json.loads(line)["key"] for line in part.read_text().splitlines()} \
        if part.exists() else set()
    for lam, lam_i, region in region_points():
        b = Beliefs(lam, lam_i, gain, 0.95)
        here = ok[(ok.lam == lam) & (ok.lam_i == lam_i)].set_index("rule")
        rules = [(name, _rule(here.loc[name])) for name in ("current", "fading")
                 if name in here.index]
        rules.append(("fading (RE design)", _rule(re_row)))
        rows, specs = {}, []
        for name, rule in rules:
            for inh in ("actual", "shadow"):
                base = {"lam": lam, "lam_i": lam_i, "region": region, "gain": gain,
                        "rule": name, "inheritance": inh, "persistence": persistence,
                        **{f"rule_{k}": v for k, v in asdict(rule).items()}}
                try:
                    eng = HybridFloorEngine(b, rule, persistence, inh)
                except ValueError as exc:
                    for d in DEPTHS:
                        key = f"{lam}|{lam_i}|{name}|{inh}|{d}"
                        rows[key] = {**base, "depth": d, "status": f"setup: {exc}"}
                    continue
                for depth in DEPTHS:
                    key = f"{lam}|{lam_i}|{name}|{inh}|{depth}"
                    if key in done:
                        continue
                    rec, known = _iterate(eng, depth)
                    rows[key] = {**base, "depth": depth, **rec}
                    specs.append({"key": key, "lam": lam, "lam_i": lam_i, "gain": gain,
                                  "rule": asdict(rule), "persistence": persistence,
                                  "inheritance": inh, "depth": depth,
                                  "time_limit": time_limit, "known": known})
        found = _run_searches(specs, workers, wall=6 * time_limit + 60)
        with part.open("a") as fh:
            for key, row in rows.items():
                if key in done:
                    continue
                row.update(found.get(key, {}))
                fh.write(json.dumps({"key": key, **row}, default=_json) + "\n")
        print(f"E7 gain={gain} ({lam}, {lam_i}) done", flush=True)
    df = pd.DataFrame([json.loads(line) for line in part.read_text().splitlines()])
    return df.drop(columns="key")


def _json(x: Any) -> Any:
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x))


SWEEP_DEPTHS = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
SWEEP_POINTS = ((0.0, 0.0), (0.1, 0.1), (0.2, 0.2), (0.3, 0.3), (0.3, 0.0), (0.5, 0.2),
                (0.8, 0.8), (1.0, 1.0))


def depth_sweep(gain: float = 0.08, time_limit: float = 60.0, persistence: float = 0.95,
                workers: int = 4) -> pd.DataFrame:
    """Smaller natural-rate declines at selected region points (shadow inheritance).

    For each point and E6-tuned rule: does a floor equilibrium exist, and how
    large is the episode? Locates the largest decline the model can absorb.
    """
    surf = pd.read_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv")
    ok = surf[surf.feasible.astype(bool)]
    rows, specs = {}, []
    for lam, lam_i in SWEEP_POINTS:
        b = Beliefs(lam, lam_i, gain, 0.95)
        here = ok[(ok.lam == lam) & (ok.lam_i == lam_i)].set_index("rule")
        for name in ("current", "fading"):
            if name not in here.index:
                continue
            rule = _rule(here.loc[name])
            eng = HybridFloorEngine(b, rule, persistence, "shadow")
            for depth in SWEEP_DEPTHS:
                key = f"{lam}|{lam_i}|{name}|{depth}"
                rec, known = _iterate(eng, depth)
                rows[key] = {"lam": lam, "lam_i": lam_i, "gain": gain, "rule": name,
                             "inheritance": "shadow", "depth": depth, **rec}
                specs.append({"key": key, "lam": lam, "lam_i": lam_i, "gain": gain,
                              "rule": asdict(rule), "persistence": persistence,
                              "inheritance": "shadow", "depth": depth,
                              "time_limit": time_limit, "known": known})
    found = _run_searches(specs, workers, wall=6 * time_limit + 60)
    for key, row in rows.items():
        row.update(found.get(key, {}))
    return pd.DataFrame(list(rows.values()))


def main() -> None:
    for gain in (0.08, 0.25):
        df = run_e7(gain)
        df.to_csv(OUT / f"e7_region_episodes_gain{gain:.2f}.csv", index=False)
        print(df.groupby(["rule", "inheritance", "depth", "existence"], dropna=False)
              .size().to_string(), flush=True)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["sweep"]:
        depth_sweep().to_csv(OUT / "e7_depth_sweep_gain0.08.csv", index=False)
    else:
        main()
