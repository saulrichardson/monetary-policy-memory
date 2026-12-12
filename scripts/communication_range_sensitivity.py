"""Post-review boundary sensitivity on the existing, separately retuned belief grids."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/communication'
# Declared before this script's first evaluation; these are scenario checks, not confidence sets.
REGIONS = [
    ('Households: narrower', 0, .2, 0, .2),
    ('Households: reference', 0, .3, 0, .3),
    ('Households: wider', 0, .4, 0, .4),
    ('Households: shifted', .1, .4, .1, .4),
    ('Professionals: wider', .7, 1, .7, 1),
    ('Professionals: reference', .8, 1, .8, 1),
    ('Professionals: narrower', .9, 1, .9, 1),
    ('Professionals: lower understanding', .7, 1, .8, 1),
    ('Professionals: lower path belief', .8, 1, .7, 1),
]


def main():
    rows, hashes = [], {}
    for gain in [.08, .25]:
        file = OUT / f'e6_surface_summary_gain{gain:.2f}.csv'
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        s = pd.read_csv(file)
        assert len(s) == 121 and not s.duplicated(['lam', 'lam_i']).any()
        for name, lo, hi, ilo, ihi in REGIONS:
            r = s[s.lam.between(lo-1e-9, hi+1e-9) & s.lam_i.between(ilo-1e-9, ihi+1e-9)]
            d = r[np.isfinite(r.current_loss) & np.isfinite(r.fading_loss)]
            benefit = 100*(d.current_loss-d.fading_loss)/d.current_loss
            benefit = benefit.mask(benefit.abs() < 1e-7, 0.0)
            assert np.allclose(benefit, -d.fading_vs_current_pct, atol=1e-8)
            rows.append(dict(region=name, gain=gain, lam_lo=lo, lam_hi=hi,
                             lam_i_lo=ilo, lam_i_hi=ihi, total=len(r), feasible=len(d),
                             median_gain=benefit.median(), min_gain=benefit.min(), max_gain=benefit.max(),
                             median_current_loss=d.current_loss.median(),
                             median_fading_loss=d.fading_loss.median(),
                             low_smoothing_share=(d.fading_rho <= .3).mean()))
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'audience_range_sensitivity.csv', index=False)
    (OUT/'audience_range_sensitivity_provenance.json').write_text(json.dumps({
        'date':'2026-12-09', 'design':'Post-review deterministic boundary perturbations; equal weight per feasible grid cell; no new optimization or population estimation.',
        'source_sha256':hashes, 'regions':REGIONS}, indent=2)+'\n')
    lines = [r'\begin{table}[p]\centering\small',
             r'\caption{Boundary sensitivity of literature-motivated scenarios. Entries show median gain from memory in percent and feasible pairs/total grid cells. All cells were already retuned separately. The ranges are sensitivity choices, not estimated population bounds.}',
             r'\label{tab:range-sensitivity}',r'\begin{tabular}{lcccc}\toprule',
             r'Scenario & $\lambda$ & $\lambda_i$ & $g=.08$ & $g=.25$\\\midrule']
    for name,lo,hi,ilo,ihi in REGIONS:
        vals=[]
        for g in [.08,.25]:
            row=df[(df.region==name)&(df.gain==g)].iloc[0]
            vals.append(f'{row.median_gain:.1f} ({int(row.feasible)}/{int(row.total)})' if row.feasible else f'-- (0/{int(row.total)})')
        lines.append(f'{name} & {lo:g}--{hi:g} & {ilo:g}--{ihi:g} & '+ ' & '.join(vals)+r'\\')
    lines += [r'\bottomrule\end{tabular}',r'\end{table}']
    (ROOT/'paper/range_sensitivity_table.tex').write_text('\n'.join(lines)+'\n')
    print(df[['region','gain','median_gain','feasible','total','median_fading_loss']].to_string(index=False))


if __name__ == '__main__':
    main()
