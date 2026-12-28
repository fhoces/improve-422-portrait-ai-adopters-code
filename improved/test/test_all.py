"""Tests on made-up files. Usage: python3 test/test_all.py [<out folder for checks.txt>]

1. Makes the made-up files (seed 422) in a temporary folder and runs code/run_all.py on them.
2. Checks the outputs against (a) a separate computation written here with plain loops and its own copy of the
   sector groups of Table A B.5, (b) the made-up population's own shares, (c) statsmodels for the regression.
3. Plants errors of the kinds the paper invites in a copy of the code or inputs; each must make a check fail.
"""
import csv
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "test"))
import make_fake  # noqa: E402


def group(code):
    """Table A B.5, typed again here on purpose (independent of inputs/sector_map.tsv)."""
    if code[:3] == "951":
        return "Information & Communication"
    c = int(code[:2])
    for lo, hi, g in [(10, 39, "Manufacturing & Utilities"), (41, 43, "Construction"), (45, 47, "Wholesale & Retail"),
                      (49, 53, "Transport & Storage"), (55, 56, "Accommodation & Food"),
                      (58, 63, "Information & Communication"), (69, 75, "Professional & Scientific Activities"),
                      (68, 68, "Administrative & Real Estate"), (77, 82, "Administrative & Real Estate")]:
        if lo <= c <= hi:
            return g
    return None


def brute_shares(path, items, wcol):
    num, den, n = {}, {}, {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if float(r["emp"]) < 10:
                continue
            vals = [r[i] for i in items]
            if all(v == "" for v in vals):
                continue
            user = 1.0 if any(v != "" and float(v) == 1 for v in vals) else 0.0
            g = group(r["isic"])
            if g is None:
                continue
            w = float(r[wcol]) if wcol else 1.0
            num[g] = num.get(g, 0) + w * user
            den[g] = den.get(g, 0) + w
            n[g] = n.get(g, 0) + 1
    return {g: (num[g] / den[g] if n[g] >= 3 else None, n[g]) for g in den}


def classes(df):
    df = df[df["emp"] >= 10].copy()
    df["size"] = pd.cut(df["emp"], [10, 20, 50, 250, np.inf], right=False).astype(str)
    df["agec"] = pd.cut(df["age"], [0, 6, 11, np.inf], right=False).astype(str)
    df.loc[df["age"].isna(), "agec"] = "missing"
    df["sec"] = df["isic"].astype(str).str[:2]
    return df


def sm_ai(path, items, wcol):
    df = classes(pd.read_csv(path, dtype={"isic": str}))
    block = df[items]
    df = df[~block.isna().all(axis=1)].copy()
    df["AI"] = (df[items] == 1).any(axis=1).astype(float)
    df = df[df["turnover"] > 0]
    df["lp"] = np.log(df["turnover"] / df["emp"])
    if wcol:
        m = smf.wls("lp ~ AI + C(size) + C(agec) + C(sec)", data=df, weights=df[wcol]).fit(cov_type="HC1")
    else:
        m = smf.ols("lp ~ AI + C(size) + C(agec) + C(sec)", data=df).fit(cov_type="HC1")
    return m.params["AI"], m.bse["AI"]


def run_pipeline(code_dir, inputs, out):
    r = subprocess.run([sys.executable, os.path.join(code_dir, "run_all.py"), inputs, out],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def checks(inputs, out):
    """Return a list of (name, ours, reference, passed)."""
    res = []
    ctab = pd.read_csv(os.path.join(inputs, "countries.tsv"), sep="\t", dtype=str).fillna("")
    long = pd.read_csv(os.path.join(out, "cross_country", "figure3_long.csv"))
    truth = pd.read_csv(os.path.join(inputs, "truth.csv"))
    ai_row = pd.read_csv(os.path.join(out, "cross_country", "tableA3_ai_row.csv"))
    for _, c in ctab.iterrows():
        items = c["ai_items"].split(",")
        b = brute_shares(os.path.join(inputs, c["file"]), items, c["weight_col"])
        mine = long[long["panel"].str.startswith(c["country"] + " ")].set_index("sector")
        for g, (share, n) in sorted(b.items()):
            ours = mine["share"].get(g, np.nan)
            same = (share is None and pd.isna(ours)) or (share is not None and abs(ours - share) < 1e-9)
            res.append((f"T1a {c['country']} {g}: share equals the separate computation", ours, share, same))
        extra = set(mine.index) - set(b)
        res.append((f"T1a {c['country']}: no sector beyond the separate computation", len(extra), 0, not extra))
        if c["weighted"] == "yes":
            # (b) the weighted shares recover the made-up population; tolerance 4 standard errors
            df = pd.read_csv(os.path.join(inputs, c["file"]), dtype={"isic": str})
            for _, t in truth[truth["country"] == c["country"]].iterrows():
                if t["sector"] not in b or b[t["sector"]][0] is None:
                    continue
                ours = mine["share"].get(t["sector"], np.nan)
                w = df.loc[[group(x) == t["sector"] for x in df["isic"]], c["weight_col"]]
                neff = w.sum() ** 2 / (w ** 2).sum()
                tol = 4 * math.sqrt(t["share_pop"] * (1 - t["share_pop"]) / neff)
                res.append((f"T1b {c['country']} {t['sector']}: within {tol:.3f} of the population share", ours,
                            t["share_pop"], abs(ours - t["share_pop"]) < tol))
        coef, se = sm_ai(os.path.join(inputs, c["file"]), items, c["weight_col"])
        row = ai_row[ai_row["panel"].str.startswith(c["country"] + " ")].iloc[0]
        res.append((f"T6/T7 {c['country']}: AI coefficient equals statsmodels", row["coef"], coef,
                    abs(row["coef"] - coef) < 1e-8))
        res.append((f"T6 {c['country']}: AI standard error equals statsmodels HC1", row["se"], se,
                    abs(row["se"] - se) < 1e-6))
        if c["country"] == "DE":
            res.append(("T6 DE: AI coefficient within 3 SE of the premium built in (0.15)", row["coef"], 0.15,
                        abs(row["coef"] - 0.15) < 3 * row["se"]))
        label = mine.index.name and long[long["panel"].str.startswith(c["country"] + " ")]["panel"].iloc[0]
        want = "(weighted)" if c["weighted"] == "yes" else "(unweighted)"
        res.append((f"T8 {c['country']}: panel labelled {want}", label, want, label.endswith(want)))
    kr = long[long["panel"].str.startswith("KR ")].set_index("sector")
    res.append(("T8 KR Accommodation & Food (2 firms): blank", kr["share"].get("Accommodation & Food"), "blank",
                pd.isna(kr["share"].get("Accommodation & Food"))))
    return res


MUTATIONS = [
    ("T2 micro firms kept", "code/country_run.py", 'df = df[df["emp"] >= s["min_employees"]]', "df = df"),
    ("T3 weights ignored in the shares", "code/country_run.py", 'np.average(x["ai"], weights=x["w"])', 'x["ai"].mean()'),
    ("T4a 951 left out of Information & Communication", "inputs/sector_map.tsv",
     "Information & Communication\t951\t951\t3\n", ""),
    ("T4b 68 put with Professional", "inputs/sector_map.tsv", "Administrative & Real Estate\t68\t68\t2",
     "Professional & Scientific Activities\t68\t68\t2"),
    ("T5 blank AI items read as 0", "code/country_run.py", "ai[all_blank] = np.nan", "pass"),
    ("T7 regression without weights", "code/country_run.py", "W = w / w.mean()", "W = np.ones_like(w)"),
    ("T8 no suppression", "code/country_run.py", 'small = (out["n_firms"] < s["min_cell_firms"])',
     'small = (out["n_firms"] < 0)'),
]


def main(report_dir):
    tmp = tempfile.mkdtemp(prefix="t422-")
    inputs = os.path.join(tmp, "inputs")
    make_fake.main(inputs)
    rc, log = run_pipeline(os.path.join(ROOT, "code"), inputs, os.path.join(tmp, "out"))
    if rc:
        sys.exit("pipeline failed:\n" + log)
    res = checks(inputs, os.path.join(tmp, "out"))
    lines = [f"{'PASS' if ok else 'FAIL'}\t{name}\tours={ours}\treference={ref}" for name, ours, ref, ok in res]
    n_fail = sum(not ok for *_, ok in res)
    lines.append(f"== {len(res) - n_fail} of {len(res)} checks passed on the unchanged code")
    for name, rel, old, new in MUTATIONS:
        mroot = os.path.join(tmp, "m")
        shutil.rmtree(mroot, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "code"), os.path.join(mroot, "code"))
        minp = os.path.join(mroot, "inputs")
        shutil.copytree(inputs, minp)
        target = os.path.join(mroot, rel) if rel.startswith("code") else os.path.join(minp, os.path.basename(rel))
        text = open(target).read()
        assert old in text, f"mutation target not found: {name}"
        open(target, "w").write(text.replace(old, new, 1))
        rc, log = run_pipeline(os.path.join(mroot, "code"), minp, os.path.join(mroot, "out"))
        if rc:
            lines.append(f"PASS\tplanted error caught: {name} (the meta step stopped)")
            continue
        mres = checks(minp, os.path.join(mroot, "out"))
        caught = [n for n, _, _, ok in mres if not ok]
        lines.append(f"{'PASS' if caught else 'FAIL'}\tplanted error caught: {name} ({len(caught)} checks fail, "
                     f"first: {caught[0] if caught else 'none'})")
        if not caught:
            n_fail += 1
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(report_dir, exist_ok=True)
    with open(os.path.join(report_dir, "checks.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[-len(MUTATIONS) - 1:]))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out")))
