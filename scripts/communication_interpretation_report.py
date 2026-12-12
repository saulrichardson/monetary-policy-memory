"""Build publication artifacts solely from cached, scored experiments."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/communication/interpretation"
FIG = ROOT / "figures/communication"
frames = []
for f in sorted(OUT.glob("*_scores.csv")):
    d = pd.read_csv(f)
    d["source_file"] = f.name
    frames.append(d)
df = pd.concat(frames, ignore_index=True)
summary = (
    df.groupby(["model", "variant"])
    .agg(
        correct=("correct", "sum"),
        n=("correct", "size"),
        accuracy=("correct", "mean"),
        determinate=("gold", lambda x: (x != "undetermined").mean()),
    )
    .reset_index()
)
summary.to_csv(OUT / "all_experiment_summary.csv", index=False)
ext = pd.concat([pd.read_csv(OUT / f"{s}_extraction.csv") for s in ["development", "confirmation"]])
exsum = (
    ext.groupby(["model", "variant"])
    .agg(
        messages=("all_coefficients", "size"),
        exact_extractions=("all_coefficients", "sum"),
        correct=("symbolic_correct", "sum"),
        n=("n", "sum"),
    )
    .reset_index()
)
exsum.to_csv(OUT / "extraction_summary.csv", index=False)
# Counts and costs are taken from original usage records, never inferred from output length.
usage = []
for path in (ROOT / "data/communication/interpretation").glob("*cache/*.jsonl"):
    for line in path.read_text().splitlines():
        r = json.loads(line)
        usage.append(
            dict(
                cache=path.parent.name,
                model=r["model"],
                request_hash=r["key"],
                cost=r["cost"],
                prompt_tokens=r["usage"].get("prompt_tokens", 0),
                completion_tokens=r["usage"].get("completion_tokens", 0),
            )
        )
u = pd.DataFrame(usage).drop_duplicates(["cache", "model", "request_hash"])
u.to_csv(OUT / "api_usage.csv", index=False)
manifest = {
    "direct_judgments": len(df),
    "unique_direct_messages": int(df.case_id.nunique()),
    "extraction_messages": len(ext),
    "symbolic_judgments": int(ext.n.sum()),
    "exact_extractions": int(ext.all_coefficients.sum()),
    "api_calls": len(u),
    "api_recorded_or_estimated_cost_usd": float(u.cost.sum()),
    "warning": "OpenAI cost uses configured per-token estimates; OpenRouter reports provider cost. Questions within a message are clustered, not independent respondents.",
}
(OUT / "experiment_totals.json").write_text(json.dumps(manifest, indent=2))
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
    }
)
fig, axs = plt.subplots(2, 2, figsize=(10, 7.7), layout="constrained")
ax = axs[0, 0]
variants = ["technical", "plain", "worked_example", "summary35", "summary65"]
labels = ["Equation", "Plain text", "+ Example", "35 words", "65 words"]
x = np.arange(len(variants))
for j, (model, color) in enumerate([("gpt54", "#176b87"), ("gemini38f", "#d27638")]):
    s = summary.set_index(["model", "variant"])
    errors = [100 * (1 - s.loc[(model, v), "accuracy"]) for v in variants]
    ax.bar(
        x + (j - 0.5) * 0.32,
        errors,
        0.32,
        color=color,
        label="GPT-5.4" if j == 0 else "Gemini 3.8 Flash",
    )
ax.set_xticks(x, labels, rotation=20)
ax.set_ylabel("Direct-answer errors (%)")
ax.set_ylim(0, 10)
ax.set_title("A. Complete messages: near-ceiling performance", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8)
ax.text(
    0.03,
    0.88,
    "Extract coefficients + compute: 0 errors\non all 1,344 rule comparisons",
    transform=ax.transAxes,
    fontsize=9,
)
ax = axs[0, 1]
variants = ["plain", "missing_duration", "conditional_iff", "conditional_floor"]
labels = ["Full rule", "Duration\nomitted", "Full trigger", "Necessary\nconditions"]
coverage = [
    summary.query('model == "gpt54" and variant == @v').determinate.iloc[0] * 100 for v in variants
]
ax.bar(labels, coverage, color=["#176b87", "#d27638", "#176b87", "#d27638"])
ax.set_ylim(0, 112)
ax.set_ylabel("Comparisons determined by the message (%)")
ax.set_title("B. Missing information limits any reader", loc="left", fontsize=11)
for i, v in enumerate(coverage):
    ax.text(i, v + 2, f"{v:.1f}%", ha="center", fontsize=9)
ax = axs[1, 0]
ge = pd.read_csv(OUT / "duration_robustness.csv")
ge = ge.query("lam==1 and lam_i==1 and gain==.08")
good = ge.rate_cap_ok
ax.plot(
    ge.loc[good, "decay"],
    ge.loc[good, "loss"],
    color="#176b87",
    lw=2,
    label="Fading rule: other gains fixed",
)
ax.plot(ge.loc[~good, "decay"], ge.loc[~good, "loss"], color="#176b87", ls=":")
ax.axhline(
    ge.current_loss.iloc[0], color="#d27638", ls="--", label="Optimized current-inflation rule"
)
ax.axvline(0.619448, color=".6", ls=":", lw=1)
ax.set_xlabel("Fraction of memory retained each quarter")
ax.set_ylabel("Stabilization loss (squared percentage points)")
ax.set_title("C. Compatible durations imply different rankings", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8)
ax = axs[1, 1]
exposure = pd.read_csv(OUT / "conditional_exposure.csv", dtype={"horizon": str})
for rho, color in [(0.0, "#777777"), (0.8, "#d27638"), (1.0, "#176b87")]:
    s = exposure[(exposure.rho == rho) & (exposure.horizon == "20")]
    ax.plot(s.delta, s.exposure, "o-", color=color, label=f"Rate persistence {rho:g}")
ax.set_xlabel("Fraction of memory retained each quarter")
ax.set_ylabel("Discounted rate exposure, 20 quarters")
ax.set_title("D. Rate smoothing amplifies duration exposure", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8)
fig.savefig(FIG / "communication_interpretation.png", dpi=220)
fig.savefig(FIG / "communication_interpretation.pdf")
plt.close(fig)
# Exact count table, generated rather than transcribed.
lines = [
    r"\begin{table}[p]\centering\small",
    r"\caption{Controlled interpretation experiments. Each entry is correct answers / questions across eight parameter settings (four development, four confirmation), with 12 questions per message. Summaries are generated once per setting and length. Symbolic answers use coefficients extracted by the same model. These are software tests, not estimates of human comprehension.}",
    r"\label{tab:interpretation}",
    r"\begin{tabular}{lccc}\toprule",
    r"Message & GPT direct & Gemini direct & Extract + compute (both) \\\midrule",
]
for v, label in [
    ("technical", "Equation"),
    ("plain", "Plain English"),
    ("worked_example", "Plain English + example"),
    ("summary35", "35-word summary"),
    ("summary65", "65-word summary"),
    ("missing_duration", "Duration omitted"),
    ("no_message", "Rule withheld"),
]:
    a = summary[(summary.model == "gpt54") & (summary.variant == v)].iloc[0]
    b = summary[(summary.model == "gemini38f") & (summary.variant == v)].iloc[0]
    e = exsum[exsum.variant == v]
    lines.append(
        f"{label} & {int(a.correct)}/{int(a.n)} & {int(b.correct)}/{int(b.n)} & {int(e.correct.sum())}/{int(e.n.sum())} "
        + r"\\"
    )
lines += [r"\bottomrule\end{tabular}", r"\end{table}"]
(ROOT / "paper/interpretation_table.tex").write_text("\n".join(lines))
print(json.dumps(manifest, indent=2))
print(summary.to_string(index=False))
