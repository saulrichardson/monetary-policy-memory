"""Summarize the focused primary-source confirmation, keeping missing cases visible."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .history_corpus import OUT


def main():
    d = pd.read_csv(OUT / "primary_targets.csv")
    valid = d[d.status.eq("ok")]
    rows = []
    for year in range(1979, 2026):
        g = valid[valid.year.eq(year)]
        for k in ["money_target", "inflation_target"]:
            status = "unscored"
            if len(g) == 2:
                status = (
                    "both_present"
                    if g[k].all()
                    else "both_absent"
                    if not g[k].any()
                    else "disagree"
                )
            rows.append(
                dict(
                    year=year,
                    feature=k,
                    status=status,
                    verbatim_both=bool(len(g) == 2 and g[k].all() and g[k + "_span_valid"].all()),
                )
            )
    a = pd.DataFrame(rows)
    a.to_csv(OUT / "primary_target_consensus.csv", index=False)
    summary = {
        "classifications": len(d),
        "valid_classifications": len(valid),
        "years_scored_by_both": int((a.feature.eq("money_target") & a.status.ne("unscored")).sum()),
        "counts": {k: g.status.value_counts().to_dict() for k, g in a.groupby("feature")},
        "positive_quote_failures": int(
            sum(
                (valid[k].eq(True) & valid[k + "_span_valid"].eq(False)).sum()
                for k in ["money_target", "inflation_target"]
            )
        ),
    }
    (OUT / "primary_target_summary.json").write_text(json.dumps(summary, indent=2))
    fig, ax = plt.subplots(figsize=(10, 3), layout="constrained")
    colors = {
        "both_present": "#147d92",
        "both_absent": "#dce2e5",
        "disagree": "#da9632",
        "unscored": "#555555",
    }
    for status in colors:
        g = a[a.status.eq(status)]
        if g.empty:
            continue
        ax.scatter(
            g.year,
            g.feature.map({"money_target": 1, "inflation_target": 0}),
            c=colors[status],
            marker="x" if status == "unscored" else "s",
            s=55,
            label={
                "both_present": "Both extractors: present",
                "both_absent": "Both: absent",
                "disagree": "Disagreement",
                "unscored": "Unscored",
            }[status],
        )
    ax.set(
        yticks=[0, 1],
        yticklabels=["Numerical inflation objective", "Monetary-growth target/range"],
        xticks=[1979, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025],
        ylim=(-0.5, 1.6),
        xlabel="First full Monetary Policy Report each year",
        title="The content of numerical policy objectives changed over time",
    )
    ax.annotate(
        "2009: participants’ views",
        xy=(2009, 0),
        xytext=(2001, 0.38),
        fontsize=8,
        arrowprops={"arrowstyle": "->", "color": "#555555"},
    )
    ax.legend(loc="upper center", ncol=4, fontsize=8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.savefig(OUT / "primary_targets_history.png", dpi=200)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
