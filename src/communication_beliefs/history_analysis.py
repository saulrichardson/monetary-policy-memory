"""Descriptive history results with separate coverage and evidence checks."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .history_corpus import OUT
from .history_measure import FEATURES
from .history_pairs import FIELDS


def main():
    d = pd.read_csv(OUT / "all_full_gpt54.csv")
    d = d[d.response_status.eq("ok")].copy()
    d["era"] = pd.cut(
        d.year,
        [1978, 1993, 2000, 2011, 2019, 2025],
        labels=["1979–93", "1994–2000", "2001–11", "2012–19", "2020–25"],
    )
    rows = []
    for (channel, era), g in d.groupby(["channel", "era"], observed=True):
        for f in FEATURES:
            rows.append(
                dict(
                    channel=channel,
                    era=str(era),
                    feature=f,
                    n=len(g),
                    raw_positive=int(g[f + "_raw"].sum()),
                    verbatim_positive=int(g[f].sum()),
                    unverified_positive=int(
                        (g[f + "_raw"].eq(True) & g[f + "_span_valid"].eq(False)).sum()
                    ),
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "era_features.csv", index=False)
    p = pd.read_csv(OUT / "pilot_full_gpt54_gemini38f.csv")
    p = p[p.response_status.eq("ok")]
    checks = []
    for f in FEATURES:
        w = p.pivot(index="doc_id", columns="model", values=f + "_raw").dropna()
        checks.append(
            dict(feature=f, n=len(w), raw_agreement=float((w.iloc[:, 0] == w.iloc[:, 1]).mean()))
        )
    pd.DataFrame(checks).to_csv(OUT / "model_agreement.csv", index=False)
    short = pd.read_csv(OUT / "pilot_first1500_gpt54.csv").set_index("doc_id")
    full = p[p.model.eq("gpt54")].set_index("doc_id")
    ids = full.index.intersection(short.index)
    budget = [
        dict(
            feature=f,
            n=len(ids),
            full=int(full.loc[ids, f + "_raw"].sum()),
            first1500=int(short.loc[ids, f + "_raw"].sum()),
        )
        for f in FEATURES
    ]
    pd.DataFrame(budget).to_csv(OUT / "word_budget_summary.csv", index=False)
    paired = pd.read_csv(OUT / "paired_channels.csv")
    pairrows = []
    for f in FIELDS:
        w = paired.pivot(index="date", columns="model", values=f)
        v = paired.pivot(index="date", columns="model", values=f + "_span_valid")
        pairrows.append(
            dict(
                feature=f,
                n=len(w),
                both_positive=int(w.all(axis=1).sum()),
                either_positive=int(w.any(axis=1).sum()),
                both_positive_verbatim=int((w.all(axis=1) & v.all(axis=1)).sum()),
                agreement=float(w.iloc[:, 0].eq(w.iloc[:, 1]).mean()),
            )
        )
    pd.DataFrame(pairrows).to_csv(OUT / "paired_summary.csv", index=False)
    fig, axs = plt.subplots(3, 1, figsize=(10, 9), layout="constrained")
    reports = d[d.channel.eq("monetary_policy_reports")].sort_values("year")
    axs[0].scatter(
        reports.year,
        reports.quantified_objective_raw.astype(int),
        c="#177b8b",
        s=35,
        label="Extractor classification",
    )
    invalid = reports[
        reports.quantified_objective_raw.eq(True)
        & reports.quantified_objective_span_valid.eq(False)
    ]
    axs[0].scatter(
        invalid.year,
        [1] * len(invalid),
        facecolors="none",
        edgecolors="#d17635",
        s=95,
        label="Quotation needs checking",
    )
    axs[0].set(
        yticks=[0, 1],
        yticklabels=["Absent", "Present"],
        title="A. Numerical objectives were present long before modern statements",
        xlabel="First Monetary Policy Report each year; one unscored report omitted",
    )
    axs[0].legend(loc="lower left", fontsize=8)
    statements = d[d.channel.eq("fomc_statements")]
    cols = [
        "quantified_objective_raw",
        "state_contingent_action_raw",
        "numerical_action_threshold_raw",
    ]
    s = statements.groupby("era", observed=True)[cols].mean()
    s.columns = ["Numerical objective", "Conditional action", "Numerical action threshold"]
    s.plot.bar(ax=axs[1], color=["#177b8b", "#da9b31", "#6f63a3"], rot=0)
    axs[1].set(
        title="B. Different kinds of specificity need separate measures",
        ylabel="Share of sampled statements",
        xlabel="",
    )
    axs[1].legend(fontsize=8)
    a = pd.DataFrame(pairrows).iloc[:3]
    axs[2].barh(
        [
            "Additional action condition",
            "Threshold is not an automatic trigger",
            "Additional policy discretion",
        ],
        a.both_positive_verbatim,
        color="#177b8b",
    )
    axs[2].set(
        xlim=(0, 15),
        xlabel="Same-day pairs: both models positive with verbatim press-conference evidence",
        title="C. Press conferences can clarify conditions and limits together",
    )
    fig.savefig(OUT / "historical_communication_prototype.png", dpi=180)
    plt.close(fig)
    summary = {
        "scored_documents": len(d),
        "coverage_by_channel": d.groupby("channel").size().to_dict(),
        "controls_correct": int(pd.read_csv(OUT / "controls.csv").correct.sum()),
        "controls_n": len(pd.read_csv(OUT / "controls.csv")),
        "pair_results": pairrows,
        "agreement": checks,
        "word_budget": budget,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
