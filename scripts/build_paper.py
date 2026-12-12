"""Regenerate empirical tables and typeset the working paper."""
import csv
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"


def rows(name):
    with (ROOT / "results/communication" / (name + "_validation.csv")).open() as stream:
        return list(csv.DictReader(stream))


def save(name, lines):
    (PAPER / name).write_text("\n".join(lines) + r"\bottomrule" + "\n")


def main():
    forecast = []
    for row in rows("heldout"):
        h = int(row["horizon"])
        label = f"{row['variable'].capitalize()}, {h} quarter" + ("s" if h != 1 else "")
        metrics = [f"{float(row[k + '_rmse']):.2f}" for k in ("model", "persistence", "mean")]
        diff, lo, hi = [f"${float(row['mse_minus_persistence' + k]):.2f}$" for k in ("", "_lo", "_hi")]
        forecast.append(" & ".join([label, row["n"], *metrics, f"{diff} [{lo}, {hi}]"]) + r"\\")
    save("forecast_rows.tex", forecast)
    survey = []
    for row in rows("survey"):
        vals = [f"{float(row['rmse_' + k]):.2f}" for k in ("anchored", "latest", "learner_slow", "learner_fast")]
        best = min(range(len(vals)), key=lambda i: float(vals[i]))
        vals[best] = r"\textbf{" + vals[best] + "}"
        survey.append(" & ".join([row["group"].capitalize(), *vals]) + r"\\")
    save("survey_rows.tex", survey)
    subprocess.run(["latexmk", "-pdf", "-halt-on-error", "-interaction=nonstopmode",
                    "-outdir=build", "paper.tex"], cwd=PAPER, check=True)
    shutil.copyfile(PAPER / "build/paper.pdf", PAPER / "paper.pdf")


if __name__ == "__main__":
    main()
