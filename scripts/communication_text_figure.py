"""Timeline of LLM text labels for FOMC statements, 2000–2025.

Run: uv run python scripts/communication_text_figure.py
Reads results/communication/text/labels_*_corpus.csv and the JK shock files;
writes figures/communication/text_labels_timeline.png.
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from communication_beliefs import labels as L  # noqa: E402
from communication_beliefs import text_validation as V  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "communication" / "text_labels_timeline.png"
BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
WINDOWS = [("considerable\nperiod", "2003-08-12", "2003-12-09"),
           ("extended\nperiod", "2009-03-18", "2011-06-22"),
           ("calendar", "2011-08-09", "2012-10-24"),
           ("6.5% unemp.\nthreshold", "2012-12-12", "2014-01-29"),
           ("make-up", "2020-09-16", "2021-11-03"),
           ("firming", "2022-03-16", "2023-12-13")]


def main() -> None:
    prim = V.load_labels(L.PRIMARY)
    recs = L.load_records(L.CORPUS)
    scheduled = {r["id"] for r in recs if r.get("scheduled")}
    s = V.statement_series(prim)
    s = s[s["statement_id"].isin(scheduled)].copy()
    s["date"] = pd.to_datetime(s["date"])
    mem = (prim.assign(m=prim["c_memory"] == "yes").groupby("statement_id")["m"].sum())
    s["memory"] = s["statement_id"].map(mem).fillna(0)
    s["dE"] = s["E"].diff()
    jk = V.jk_series()
    jk["date"] = pd.to_datetime(jk["date"])
    m = s.merge(jk[["date", "path"]], on="date", how="inner").dropna(subset=["path", "dE"])

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRAY, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2})
    fig, ax = plt.subplots(3, 1, figsize=(10, 7.2), sharex=True, constrained_layout=True,
                           gridspec_kw={"height_ratios": [1.3, 0.8, 1.1]})
    for a in ax:
        for _, lo, hi in WINDOWS:
            a.axvspan(pd.Timestamp(lo), pd.Timestamp(hi), color="#efefef", lw=0)
        a.spines[["top", "right"]].set_visible(False)
    a = ax[0]
    a.step(s["date"], s["E"], where="post", color=BLUE, lw=2)
    a.set_yticks([0, 1, 2, 3], ["none", "direction", "duration", "calendar /\nthreshold"])
    a.set_title("A. Most explicit rate-path guidance in each scheduled statement (GPT-5.4 labels)",
                loc="left", color=INK, fontsize=10)
    for name, lo, hi in WINDOWS:
        mid = pd.Timestamp(lo) + (pd.Timestamp(hi) - pd.Timestamp(lo)) / 2
        narrow = name.startswith(("calendar", "6.5%"))  # adjacent bands: label vertically
        a.text(mid, 3.15 if narrow else 3.3, name.replace(" unemp.\n", " ") if narrow else name,
               ha="center", va="bottom", fontsize=6.5, color=INK2,
               rotation=90 if narrow else 0)
    a.set_ylim(-0.2, 4.9)
    b = ax[1]
    b.bar(s["date"], s["memory"], width=25, color=BLUE)
    b.set_ylabel("sentences")
    b.set_title("B. Sentences promising make-up of past inflation misses", loc="left",
                color=INK, fontsize=10)
    c = ax[2]
    ch = m["dE"] != 0
    c.scatter(m.loc[~ch, "date"], m.loc[~ch, "path"].abs(), s=10, color=GRAY,
              label=f"guidance type unchanged (n={int((~ch).sum())})")
    c.scatter(m.loc[ch, "date"], m.loc[ch, "path"].abs(), s=28, color=ORANGE,
              edgecolor="white", lw=1, label=f"guidance type changed (n={int(ch.sum())})")
    c.set_ylabel("|path surprise| (pp)")
    c.set_title("C. Market path surprise at each meeting", loc="left", color=INK, fontsize=10)
    c.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    c.set_yscale("symlog", linthresh=0.02)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, bbox_inches="tight")
    print(f"wrote {OUT}; statements {len(s)}, matched meetings {len(m)}, "
          f"max memory sentences {int(np.max(s['memory']))}")


if __name__ == "__main__":
    main()
