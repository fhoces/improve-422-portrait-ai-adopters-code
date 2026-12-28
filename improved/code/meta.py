"""Meta step: what the OECD does with the country outputs (Section 3.2, page 23).

Reads each country's output folder, checks it (metadata present, no cell under the threshold left visible),
and assembles the cross-country tables behind Figure 3 (share of AI users by broad sector, one column per
country, sorted within country), Figure 1 (by size class) and Table A A.3 (AI row of the baseline productivity
regression). Nothing is pooled across countries: the paper reports each country on its own.
"""
import json
import os
import sys

import pandas as pd


def assemble(country_dirs, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sec, size, prod, problems = [], [], [], []
    for d in country_dirs:
        mpath = os.path.join(d, "metadata.json")
        if not os.path.exists(mpath):
            sys.exit(f"meta step: {mpath} missing")
        meta = json.load(open(mpath))
        thr = meta["settings"]["min_cell_firms"]
        label = f"{meta['country']} {meta['year']} ({'weighted' if meta['weighted'] else 'unweighted'})"
        s = pd.read_csv(os.path.join(d, "share_by_sector.csv"))
        visible = s[s["share"].notna()]
        if (visible["n_firms"] < thr).any():
            problems.append(f"{meta['country']}: a visible cell under {thr} firms")
        s["rank"] = s["share"].rank(ascending=False, method="first")
        s.insert(0, "panel", label)
        sec.append(s)
        z = pd.read_csv(os.path.join(d, "share_by_size.csv"))
        z.insert(0, "panel", label)
        size.append(z)
        p = pd.read_csv(os.path.join(d, "productivity.csv"))
        p.insert(0, "panel", label)
        prod.append(p)
    sec = pd.concat(sec)
    sec.to_csv(os.path.join(out_dir, "figure3_long.csv"), index=False)
    wide = sec.pivot(index="sector", columns="panel", values="share")
    wide.round(4).to_csv(os.path.join(out_dir, "figure3_table.csv"))
    pd.concat(size).to_csv(os.path.join(out_dir, "figure1_long.csv"), index=False)
    prod = pd.concat(prod)
    prod.to_csv(os.path.join(out_dir, "tableA3_long.csv"), index=False)
    ai = prod[prod["term"] == "AI"][["panel", "coef", "se", "n_obs"]]
    ai.to_csv(os.path.join(out_dir, "tableA3_ai_row.csv"), index=False)
    top = sec.sort_values("share", ascending=False).groupby("panel").head(1)[["panel", "sector", "share"]]
    top.to_csv(os.path.join(out_dir, "figure3_top_sector.csv"), index=False)
    with open(os.path.join(out_dir, "meta_problems.txt"), "w") as f:
        f.write("\n".join(problems) + ("\n" if problems else "none\n"))
    return problems
