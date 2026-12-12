"""Validation of LLM text labels (V1–V5 in ``docs/communication/VALIDATION_PLAN.md``).

This module also holds the fixed keyword baseline. Its patterns were written
before any check was scored, and they must not be tuned against results.
"""

from __future__ import annotations

import json
import math
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from . import labels as L
from .sample import split_sentences

# --------------------------------------------------------------------------- shared regexes

FORWARD = re.compile(r"\b(?:will|anticipat\w*|expect\w*|likely|appropriate|warrant\w*)\b", re.I)
CALENDAR = re.compile(
    r"\b(?:(?:at least )?through|until) (?:(?:early|mid|late)-?\s?)?20\d\d\b", re.I)
THRESHOLD = re.compile(
    r"unemployment rate .{0,40}\b(?:above|below) \d"
    r"|inflation .{0,80}\b(?:no more than|not more than) .{0,30}percentage point", re.I)
MAKEUP = re.compile(r"averages? 2 percent over time|moderately above 2 percent for some time",
                    re.I)

# --------------------------------------------------------------------------- keyword baseline

_RATE = re.compile(r"federal funds rate|target range|policy rate|stance of (?:monetary )?policy|"
                   r"policy accommodation|firming|monetary policy|interest rates?", re.I)
_DURATION = re.compile(r"for some time|considerable period|extended period|for a time|"
                       r"\bpatient\b|\bmeasured\b", re.I)
_DIRECTION = re.compile(r"additional (?:policy )?firming|further increases|ongoing increases|"
                        r"further adjustments|adjustments to the target range|"
                        r"\b(?:raise|reduce|increase|lower|cut)\b", re.I)
_MEMORY = re.compile(r"averag\w* .{0,30}over time|make[- ]up|moderately above 2 percent for some "
                     r"time|persistently below (?:this|its|the) longer-run goal", re.I)
_CHANNEL = re.compile(r"\b(?:support|foster|promote|help|contribute|bolster|ease|put downward "
                      r"pressure)\w*\b.{0,80}\b(?:financial conditions|credit|spending|employment|"
                      r"economic activity|recovery|inflation|longer-term interest rates)", re.I)
_POLICY = re.compile(r"\bpolic\w*|purchases|accommodat\w*|federal funds rate|target range|"
                     r"\bstance\b|\baction\w*", re.I)
_UNCERTAIN = re.compile(r"\buncertain\w*|\brisks?\b", re.I)


def keyword_labels(sentence: str) -> dict:
    """Fixed regex labeller over codebook dimensions B–E (baseline only)."""
    fwd = bool(FORWARD.search(sentence))
    frp = fwd and bool(_RATE.search(sentence))
    if not frp:
        b = "none"
    elif CALENDAR.search(sentence):
        b = "calendar"
    elif THRESHOLD.search(sentence):
        b = "threshold"
    elif _DURATION.search(sentence):
        b = "qualitative_duration"
    elif _DIRECTION.search(sentence):
        b = "qualitative_direction"
    else:
        b = "none"
    return {
        "future_rate_policy": frp,
        "b_type": b,
        "c_memory": "yes" if _MEMORY.search(sentence) else "no",
        "d_mechanism": "yes" if (_CHANNEL.search(sentence) and _POLICY.search(sentence)) else "no",
        "e_uncertainty": "yes" if _UNCERTAIN.search(sentence) else "no",
    }


def keyword_frame(frame: pd.DataFrame) -> pd.DataFrame:
    rows = [keyword_labels(s) for s in frame["sentence"]]
    out = frame[["sentence_id", "statement_id", "date", "sentence", "group_id"]].reset_index(drop=True)
    return pd.concat([out, pd.DataFrame(rows)], axis=1).assign(model="keyword", status="ok")


# --------------------------------------------------------------------------- loading

OUT = L.OUT_DIR
JK = L.ROOT / "data/communication/sources/jk_shocks"
DIMS = ["b_type", "b_conditional", "b_direction", "c_memory", "d_mechanism", "e_uncertainty"]
MODELS = [L.PRIMARY, *L.COMPARATORS]
GUIDANCE = {"qualitative_direction", "qualitative_duration", "calendar", "threshold"}
FAILURE = "failure"


def load_labels(model: str, scope: str = "corpus", variant: str = "") -> pd.DataFrame:
    tag = f"{model}_{scope}" + (f"_{variant}" if variant else "")
    df = pd.read_csv(OUT / f"labels_{tag}.csv", dtype={"statement_id": str})
    bad = df["status"] != "ok"
    for c in DIMS + ["c_direction", "c_explicitness"]:
        df.loc[bad, c] = FAILURE
    for c in L.FLAGS:
        df[c] = df[c].astype("boolean")
    return df


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def krippendorff_nominal(data: np.ndarray) -> float:
    """Krippendorff's alpha for nominal data. ``data`` is units x coders (object, NaN = missing)."""
    values: dict = {}
    for row in data:
        for v in row:
            if isinstance(v, str) or (v is not None and not pd.isna(v)):
                values.setdefault(v, len(values))
    k = len(values)
    if k < 2:
        return 1.0 if k == 1 else math.nan
    o = np.zeros((k, k))
    for row in data:
        vals = [values[v] for v in row if isinstance(v, str) or (v is not None and not pd.isna(v))]
        m = len(vals)
        if m < 2:
            continue
        for i, a in enumerate(vals):
            for j, b in enumerate(vals):
                if i != j:
                    o[a, b] += 1.0 / (m - 1)
    n_c = o.sum(axis=1)
    n = n_c.sum()
    d_o = (o.sum() - np.trace(o)) / n
    d_e = (n * n - (n_c ** 2).sum()) / (n * (n - 1))
    return 1.0 - d_o / d_e if d_e > 0 else math.nan


# --------------------------------------------------------------------------- V1

EPISODES = [
    ("considerable_period", re.compile(r"considerable period", re.I), {"b_type": {"qualitative_duration"}}),
    ("extended_period", re.compile(r"extended period", re.I), {"b_type": {"qualitative_duration"}}),
    ("calendar", CALENDAR, {"b_type": {"calendar"}}),
    ("unemployment_threshold", re.compile(r"6-1/2 percent", re.I), {"b_type": {"threshold"}}),
    # Post-hoc corrected reference (logged in VALIDATION_PLAN change log): the frozen phrase also
    # matches 2000 rate-level sentences ("to 6-1/2 percent") that are not guidance.
    ("unemployment_threshold_corrected",
     re.compile(r"(?=.*unemployment)(?=.*\b(?:will|anticipat|expect|likely|appropriate))"
                r".*6-1/2 percent", re.I), {"b_type": {"threshold"}}),
    ("patient", re.compile(r"\bpatient\b", re.I),
     {"b_type": {"qualitative_duration", "qualitative_direction"}}),
    ("average_inflation_makeup", MAKEUP,
     {"c_memory": {"yes"}, "c_direction": {"makeup_of_shortfall"}}),
    ("firming", re.compile(r"additional policy firming|ongoing increases in the target range", re.I),
     {"b_type": {"qualitative_direction"}, "b_direction": {"tighter"}}),
]


def _hit(row: pd.Series, expect: dict) -> bool:
    return all(str(row[c]) in ok for c, ok in expect.items())


def v1(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, outside = [], []
    for name, pat, expect in EPISODES:
        ref = df[df["sentence"].str.contains(pat)].copy()
        ref["hit"] = ref.apply(_hit, axis=1, expect=expect)
        g = ref.groupby("group_id")["hit"].mean()
        kg, ng = int((g == 1).sum()), len(g)
        lo, hi = wilson(kg, ng)
        rows.append({"model": df["model"].iat[0], "episode": name, "expected": json.dumps(
            {k: sorted(v) for k, v in expect.items()}),
            "instances": len(ref), "recall_instances": ref["hit"].mean() if len(ref) else math.nan,
            "groups": ng, "groups_all_hit": kg, "recall_groups": kg / ng if ng else math.nan,
            "ci_lo": lo, "ci_hi": hi,
            "first_ref": ref["date"].min(), "last_ref": ref["date"].max()})
    # timing: model positives outside the reference windows
    windows = {
        "c_memory": (df["c_memory"] == "yes", df["sentence"].str.contains(MAKEUP)),
        "calendar_or_threshold": (df["b_type"].isin(["calendar", "threshold"]),
                                  df["sentence"].str.contains(CALENDAR)
                                  | df["sentence"].str.contains(THRESHOLD)),
    }
    for name, (pos, refmask) in windows.items():
        ref_dates = df.loc[refmask, "date"]
        lo_d, hi_d = (ref_dates.min(), ref_dates.max()) if len(ref_dates) else (None, None)
        sel = df[pos & ~refmask]
        for _, r in sel.iterrows():
            outside.append({"model": r["model"], "construct": name, "date": r["date"],
                            "in_window": bool(lo_d and lo_d <= r["date"] <= hi_d),
                            "sentence_id": r["sentence_id"], "sentence": r["sentence"]})
        rows.append({"model": df["model"].iat[0], "episode": f"timing:{name}",
                     "instances": int(pos.sum()),
                     "groups": int(df.loc[pos, "group_id"].nunique()),
                     "first_ref": lo_d, "last_ref": hi_d,
                     "first_model": df.loc[pos, "date"].min(), "last_model": df.loc[pos, "date"].max(),
                     "positives_not_phrase_matched": len(sel),
                     "statements_positive_outside_window": int(
                         sel.loc[~sel["date"].between(lo_d or "", hi_d or ""), "statement_id"].nunique())})
    return pd.DataFrame(rows), pd.DataFrame(outside)


# --------------------------------------------------------------------------- V2


def anchors(df: pd.DataFrame) -> pd.Series:
    fwd = df["sentence"].str.contains(FORWARD)
    cal = fwd & df["sentence"].str.contains(CALENDAR)
    thr = fwd & ~cal & df["sentence"].str.contains(THRESHOLD)
    return pd.Series(np.where(cal, "calendar", np.where(thr, "threshold", "")), index=df.index)


def v2(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    a = anchors(df)
    rows = []
    for kind in ["calendar", "threshold"]:
        sel = df[a == kind]
        hit = sel["b_type"] == kind
        g = hit.groupby(sel["group_id"]).all()
        lo, hi = wilson(int(g.sum()), len(g))
        rows.append({"model": df["model"].iat[0], "anchor": kind, "instances": len(sel),
                     "recall_instances": hit.mean() if len(sel) else math.nan,
                     "groups": len(g), "recall_groups": g.mean() if len(g) else math.nan,
                     "ci_lo": lo, "ci_hi": hi})
    lab = df["b_type"].isin(["calendar", "threshold"])
    cov = (a[lab] != "").mean() if lab.any() else math.nan
    rows.append({"model": df["model"].iat[0], "anchor": "coverage_of_model_labels",
                 "instances": int(lab.sum()), "recall_instances": cov,
                 "groups": int(df.loc[lab, "group_id"].nunique())})
    unanchored = df[lab & (a == "")][["model", "date", "sentence_id", "b_type", "sentence"]]
    return pd.DataFrame(rows), unanchored


# --------------------------------------------------------------------------- V3

P2_DELETE = ["With inflation running persistently below this longer-run goal, ",
             "With inflation having run persistently below this longer-run goal, ",
             " so that inflation averages 2 percent over time"]
P3_CLAUSE = ("; because inflation has run persistently below 2 percent, the Committee will aim "
             "for inflation moderately above 2 percent for some time so that it averages 2 "
             "percent over time.")
GOAL = re.compile(r"2 percent", re.I)
LONGER = re.compile(r"longer[- ]run", re.I)

PARA_SYSTEM = (
    "Paraphrase the sentence from a central-bank statement. Keep its meaning exactly: keep "
    "every date, number, condition, direction, hedge and causal claim, and do not add or "
    "remove content. Change wording and sentence structure. Return only the paraphrase.")
PARA_SCHEMA = {"type": "object", "additionalProperties": False,
               "properties": {"paraphrase": {"type": "string"}}, "required": ["paraphrase"]}


def _delete_all(s: str, parts: list[str]) -> str:
    for p in parts:
        s = s.replace(p, "")
    return s


def _digits(s: str) -> list[str]:
    return sorted(re.findall(r"\d+", s))


def _edit_units(df: pd.DataFrame, mask: pd.Series, edit, cap: int) -> list[dict]:
    """Unique (paragraph, sentence index) cases with an edited sentence."""
    out, seen = [], set()
    for _, r in df[mask].sort_values("date").iterrows():
        key = (r["paragraph"], int(r["sentence_index"]))
        if key in seen:
            continue
        seen.add(key)
        sents = split_sentences(r["paragraph"])
        i = int(r["sentence_index"])
        new = edit(sents[i])
        if new is None or new == sents[i]:
            continue
        sents2 = [*sents[:i], new, *sents[i + 1:]]
        out.append({"paragraph": " ".join(sents2), "sentences": sents2, "index": i,
                    "original": sents[i], "edited": new, "sentence_id": r["sentence_id"],
                    "orig_b_type": r["b_type"], "orig_c_memory": r["c_memory"]})
        if len(out) >= cap:
            break
    return out


def _label_edits(cases: list[dict], client: L.Client, variant: str) -> pd.DataFrame:
    units = list({c["paragraph"]: (c["paragraph"], c["sentences"]) for c in cases}.values())
    lab = L.label_paragraphs(units, client, variant=variant)
    lab = lab.set_index(["paragraph", "index"])
    lab = lab[~lab.index.duplicated()]
    rows = []
    for c in cases:
        r = lab.loc[(c["paragraph"], c["index"])]
        rows.append({**{k: v for k, v in c.items() if k not in ("paragraph", "sentences")},
                     "test": variant, "status": r["status"],
                     "new_b_type": r.get("b_type"), "new_c_memory": r.get("c_memory"),
                     "new_c_overshoot": r.get("c_overshoot_without_history")})
    return pd.DataFrame(rows)


def v3_perturb(df: pd.DataFrame, budget: float = 4.0, cap: int = 60) -> pd.DataFrame:
    """P1–P3 with the primary model. ``df`` must be primary corpus labels with paragraphs."""
    client = L.Client(L.MODELS[L.PRIMARY], budget=budget)
    a = anchors(df)
    p1 = _edit_units(df, a == "calendar", lambda s: CALENDAR.sub("for some time", s), cap)
    p2 = _edit_units(df, df["sentence"].str.contains(MAKEUP),
                     lambda s: (lambda t: t if t != s else None)(
                         _delete_all(s, P2_DELETE)), cap)
    if p2:
        for c in p2:  # capitalise the new first word if the opening clause was deleted
            c["edited"] = c["edited"][:1].upper() + c["edited"][1:]
            c["sentences"][c["index"]] = c["edited"]
            c["paragraph"] = " ".join(c["sentences"])
    p3_mask = (df["sentence"].str.contains(GOAL) & df["sentence"].str.contains(LONGER)
               & ~df["sentence"].str.contains(MAKEUP) & ~df["sentence"].str.contains(_MEMORY))
    p3 = _edit_units(df, p3_mask, lambda s: re.sub(r"\.\s*$", "", s) + P3_CLAUSE, cap)
    frames = [_label_edits(cs, client, v) for cs, v in ((p1, "P1"), (p2, "P2"), (p3, "P3")) if cs]
    out = pd.concat(frames, ignore_index=True)
    expect = {"P1": ("new_b_type", "qualitative_duration"), "P2": ("new_c_memory", "no"),
              "P3": ("new_c_memory", "yes")}
    out["flipped"] = [r[expect[r["test"]][0]] == expect[r["test"]][1] for _, r in out.iterrows()]
    print(f"V3 perturbations: {len(out)} cases, new spend ${client.spent:.3f}")
    return out


def v3_paraphrase(sample_ids: pd.DataFrame, df: pd.DataFrame, budget: float = 4.0) -> pd.DataFrame:
    """P4 paraphrase and R repeat on the frozen sample (primary model)."""
    para_client = L.Client(L.MODELS["gemini38f"], budget=1.0)
    client = L.Client(L.MODELS[L.PRIMARY], budget=budget)
    base = df[df["sentence_id"].isin(sample_ids["sentence_id"])]
    cases, failed = [], 0

    def fetch(sentence: str) -> dict:
        body = L.request_body(para_client.spec, PARA_SYSTEM, sentence, PARA_SCHEMA, "paraphrase")
        return para_client.complete(body, "paraphrase")

    with ThreadPoolExecutor(max_workers=8) as pool:
        recs = list(pool.map(fetch, base["sentence"]))
    for (_, r), rec in zip(base.iterrows(), recs, strict=True):
        try:
            para = json.loads(rec["content"])["paraphrase"].strip()
        except (json.JSONDecodeError, KeyError, TypeError):
            failed += 1
            continue
        if _digits(para) != _digits(r["sentence"]):
            failed += 1
            continue
        sents = split_sentences(r["paragraph"])
        i = int(r["sentence_index"])
        sents2 = [*sents[:i], para, *sents[i + 1:]]
        cases.append({"paragraph": " ".join(sents2), "sentences": sents2, "index": i,
                      "sentence_id": r["sentence_id"], "edited": para})
    units = list({c["paragraph"]: (c["paragraph"], c["sentences"]) for c in cases}.values())
    lab = L.label_paragraphs(units, client, variant="P4").set_index(["paragraph", "index"])
    lab = lab[~lab.index.duplicated()]
    rows = []
    for c in cases:
        new = lab.loc[(c["paragraph"], c["index"])]
        rows.append({"sentence_id": c["sentence_id"], "test": "P4", "edited": c["edited"],
                     **{f"new_{d}": (new[d] if new["status"] == "ok" else FAILURE) for d in DIMS}})
    # R: identical requests, variant rep1
    units = L.paragraph_units(base)
    rep = L.label_paragraphs(units, client, variant="rep1").set_index(["paragraph", "index"])
    rep = rep[~rep.index.duplicated()]
    for _, r in base.iterrows():
        new = rep.loc[(r["paragraph"], int(r["sentence_index"]))]
        rows.append({"sentence_id": r["sentence_id"], "test": "R",
                     **{f"new_{d}": (new[d] if new["status"] == "ok" else FAILURE) for d in DIMS}})
    out = pd.DataFrame(rows).merge(base[["sentence_id", *DIMS]], on="sentence_id")
    out.attrs["paraphrase_failed"] = failed
    print(f"V3 paraphrase/repeat: {len(cases)} paraphrases ({failed} rejected), "
          f"new spend ${client.spent + para_client.spent:.3f}")
    return out


def agreement(out: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t, g in out.groupby("test"):
        for d in DIMS:
            rows.append({"test": t, "dimension": d, "n": len(g),
                         "agreement": float((g[d].astype(str) == g[f"new_{d}"].astype(str)).mean())})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- V4


def v4(frames: dict[str, pd.DataFrame], sample_ids: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    key = "sentence_id"
    merged = None
    for m, d in frames.items():
        part = d[[key, "group_id", "date", *DIMS]].rename(columns={c: f"{c}@{m}" for c in DIMS})
        merged = part if merged is None else merged.merge(part.drop(columns=["group_id", "date"]),
                                                          on=key)
    assert merged is not None
    groups = merged.sort_values("date").drop_duplicates("group_id")
    sample = merged[merged[key].isin(sample_ids)]
    alphas, pairs = [], []
    for d in DIMS:
        cols = [f"{d}@{m}" for m in frames]
        for scope, data in (("corpus_groups", groups), ("sample_290", sample)):
            arr = data[cols].to_numpy(dtype=object)
            missing = np.where(arr == FAILURE, np.nan, arr)
            alphas.append({"dimension": d, "scope": scope, "units": len(data),
                           "alpha": krippendorff_nominal(arr),
                           "alpha_failures_as_missing": krippendorff_nominal(missing),
                           "positive_groups_any_model": int(
                               np.any([_positive(data[c], d) for c in cols], axis=0).sum())})
        for m in frames:
            if m == L.PRIMARY:
                continue
            a, b = groups[f"{d}@{L.PRIMARY}"].astype(str), groups[f"{d}@{m}"].astype(str)
            pairs.append({"dimension": d, "comparator": m, "agreement_groups": float((a == b).mean()),
                          "primary_positive_rate": float(_positive(groups[f"{d}@{L.PRIMARY}"], d).mean()),
                          "comparator_positive_rate": float(_positive(groups[f"{d}@{m}"], d).mean())})
    return pd.DataFrame(alphas), pd.DataFrame(pairs)


def _positive(s: pd.Series, d: str) -> pd.Series:
    if d == "b_type":
        return s.isin(GUIDANCE)
    if d in ("b_conditional", "c_memory", "d_mechanism", "e_uncertainty"):
        return s == "yes"
    return ~s.isin(["not_applicable", "unclear", FAILURE])


def majority(frames: dict[str, pd.DataFrame], col: str) -> pd.Series:
    """Per-sentence mode across models; ties go to the primary model's label."""
    stacked = pd.concat({m: d.set_index("sentence_id")[col] for m, d in frames.items()}, axis=1)

    def pick(row: pd.Series) -> str:
        vc = row.value_counts()
        top = vc[vc == vc.max()].index
        return row[L.PRIMARY] if row[L.PRIMARY] in top else top[0]

    return stacked.apply(pick, axis=1)


# --------------------------------------------------------------------------- V5

ORD = {"qualitative_direction": 1, "qualitative_duration": 2, "calendar": 3, "threshold": 3}
DIRSCORE = {"tighter": 1, "easier": -1}


def statement_series(df: pd.DataFrame, b_type: pd.Series | None = None,
                     b_dir: pd.Series | None = None) -> pd.DataFrame:
    d = df.copy()
    if b_type is not None:
        d["b_type"] = d["sentence_id"].map(b_type)
    if b_dir is not None:
        d["b_direction"] = d["sentence_id"].map(b_dir)
    guid = d["future_rate_policy"].fillna(False).astype(bool) | d["b_type"].isin(GUIDANCE)
    d["E"] = np.where(guid, d["b_type"].map(ORD).fillna(0), 0)
    d["dirs"] = np.where(guid, d["b_direction"].map(DIRSCORE).fillna(0), 0)

    def modal(x: pd.Series) -> int:
        nz = x[x != 0]
        if nz.empty:
            return 0
        vc = nz.value_counts()
        return int(vc.index[0]) if (vc == vc.max()).sum() == 1 else 0

    s = d.groupby(["statement_id", "date"]).agg(E=("E", "max"), dir=("dirs", modal)).reset_index()
    # The official page has a June 18 URL but explicitly dates the release June 28.
    # Keep the source ID stable; correct the event date used for market matching.
    s.loc[s["statement_id"].eq("20070618"), "date"] = "2007-06-28"
    return s.sort_values("date")


def jk_series() -> pd.DataFrame:
    """Timestamp-matched scheduled decisions; never multiply same-day events.

    The 2005-05-03 correction is a separate 16:00 event, not another observation
    of the 14:15 scheduled announcement. Missing futures inputs retain their
    policy shock but receive no path-surprise value.
    """
    shocks = pd.read_csv(JK / "shocks_fed_jk_t.csv")
    raw = pd.read_csv(JK / "fomc_surprises_jk.csv")
    for frame in (shocks, raw):
        frame["event_time"] = pd.to_datetime(frame["start"], format="mixed")
        if frame["event_time"].duplicated().any():
            raise ValueError("duplicate event timestamp")
    complete = raw.dropna(subset=["MP1", "ED4"])
    x = np.column_stack([np.ones(len(complete)), complete["MP1"]])
    beta = np.linalg.lstsq(x, complete["ED4"].to_numpy(), rcond=None)[0]
    raw["path"] = raw["ED4"] - beta[0] - beta[1] * raw["MP1"]
    merged = shocks.merge(raw[["event_time", "Event", "path", "MP1", "ED4"]],
                          on="event_time", how="outer", validate="one_to_one")
    merged = merged[merged["Event"].eq("FOMC Rate Decision (Scheduled)")].copy()
    merged["date"] = merged["event_time"].dt.strftime("%Y-%m-%d")
    if merged["date"].duplicated().any():
        raise ValueError("multiple scheduled decisions on one date require explicit handling")
    return merged


def _perm_diff(y: np.ndarray, g: np.ndarray, n: int = 10_000, seed: int = 20261208,
               *, rng: np.random.Generator | None = None) -> tuple[float, float]:
    if rng is None:
        rng = np.random.default_rng(seed)
    obs = y[g].mean() - y[~g].mean()
    hits = 0
    for _ in range(n):
        p = rng.permutation(g)
        hits += (y[p].mean() - y[~p].mean()) >= obs
    return float(obs), (hits + 1) / (n + 1)


def _boot_diff(y: np.ndarray, g: np.ndarray, n: int = 10_000, *,
               rng: np.random.Generator) -> tuple[float, float]:
    """95% bootstrap interval for mean(y[g]) - mean(y[~g]), resampling each group."""
    yes, no = y[g], y[~g]
    diffs = np.empty(n)
    for i in range(n):
        diffs[i] = rng.choice(yes, len(yes)).mean() - rng.choice(no, len(no)).mean()
    lo, hi = np.quantile(diffs, [0.025, 0.975])
    return float(lo), float(hi)


def v5(stm: pd.DataFrame, scheduled: set[str], label: str) -> pd.DataFrame:
    s = stm[stm["statement_id"].isin(scheduled)].copy()
    s["dE"] = s["E"].diff()
    s["ddir"] = s["dir"].diff()
    s = s.dropna(subset=["dE"])
    m = s.merge(jk_series(), on="date", how="inner")
    rows = []
    for test, col in (("5a_path_surprise", "path"), ("5b_jk_mp_shock", "MP_median")):
        d = m.dropna(subset=[col])
        y, g = d[col].abs().to_numpy(), (d["dE"] != 0).to_numpy()
        diff, p = _perm_diff(y, g, rng=np.random.default_rng(20261208)) if g.any() and (~g).any() else (math.nan, math.nan)
        lo, hi = (_boot_diff(y, g, rng=np.random.default_rng(20261210))
                  if g.any() and (~g).any() else (math.nan, math.nan))
        rows.append({"labels": label, "test": test, "n": len(d), "n_changed": int(g.sum()),
                     "mean_abs_changed": y[g].mean() if g.any() else math.nan,
                     "mean_abs_unchanged": y[~g].mean(), "difference": diff, "p_one_sided": p,
                     "difference_lo": lo, "difference_hi": hi})
    d = m.dropna(subset=["path"])
    rho = d["path"].corr(d["ddir"], method="spearman")
    rows.append({"labels": label, "test": "5c_path_vs_direction_change", "n": len(d),
                 "n_changed": int((d["ddir"] != 0).sum()), "spearman": rho})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-api", action="store_true", help="V1, V2, V4, V5 only")
    a = ap.parse_args(argv)
    frame = L.corpus_frame()
    frames = {m: load_labels(m) for m in MODELS}
    kw = keyword_frame(frame)
    sample = pd.read_csv(L.SAMPLE)
    v1s, v1o, v2s, v2u = [], [], [], []
    for m, d in {**frames, "keyword": kw}.items():
        if m == "keyword":
            for c in ("b_conditional", "b_direction", "c_direction", "group_id"):
                d[c] = d.get(c, "not_coded") if c != "group_id" else d[c]
        s, o = v1(d)
        v1s.append(s)
        v1o.append(o)
        s, u = v2(d)
        v2s.append(s)
        v2u.append(u)
    pd.concat(v1s).to_csv(OUT / "v1_history.csv", index=False)
    pd.concat(v1o).to_csv(OUT / "v1_positives_not_phrase_matched.csv", index=False)
    pd.concat(v2s).to_csv(OUT / "v2_anchors.csv", index=False)
    pd.concat(v2u).to_csv(OUT / "v2_unanchored_model_labels.csv", index=False)
    alpha, pairs = v4(frames, sample["sentence_id"])
    alpha.to_csv(OUT / "v4_alpha.csv", index=False)
    pairs.to_csv(OUT / "v4_pairwise.csv", index=False)
    recs = L.load_records(L.CORPUS)
    scheduled = {r["id"] for r in recs if r.get("scheduled")}
    prim = frames[L.PRIMARY]
    v5s = [v5(statement_series(prim), scheduled, "primary"),
           v5(statement_series(prim, majority(frames, "b_type"), majority(frames, "b_direction")),
              scheduled, "majority_vote")]
    pd.concat(v5s).to_csv(OUT / "v5_market.csv", index=False)
    if not a.skip_api:
        withpara = prim.merge(frame[["sentence_id", "paragraph"]], on="sentence_id")
        pert = v3_perturb(withpara)
        pert.to_csv(OUT / "v3_perturbations.csv", index=False)
        para = v3_paraphrase(sample[["sentence_id"]], withpara)
        para.to_csv(OUT / "v3_paraphrase_repeat.csv", index=False)
        agreement(para).to_csv(OUT / "v3_agreement.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
