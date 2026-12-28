"""Country run: what each statistical office runs on its own confidential firm file.

Written by the census project from the paper (Box 2, pages 25-26; Table A B.3 to B.5), not the authors' program,
which is not public. Input: one firm-level CSV and one line of the country table. Output: aggregate files only
(shares by broad sector and by size class, and the baseline productivity regression), with small cells blanked,
as the paper says only aggregates leave each country.

Firm file columns (names of ours; Box 2 lists the content): firm_id, year, emp (persons employed), turnover,
isic (ISIC Rev.4 / NACE Rev.2 code, up to 4 digits), age (years, may be blank), the AI items named in the
country table (1 yes, 0 no, blank), and the weight column named in the country table when the survey has one.
"""
import json
import os
import sys

import numpy as np
import pandas as pd


def load_settings(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: v["value"] for k, v in raw.items() if not k.startswith("_")}


def load_sector_map(path):
    m = pd.read_csv(path, sep="\t")
    need = {"group", "isic_from", "isic_to", "digits"}
    if not need.issubset(m.columns):
        sys.exit(f"sector map {path}: columns {need} needed")
    return m


def broad_sector(isic, smap):
    """Map an ISIC code (string, 2 to 4 digits) to the group of Table A B.5. 3-digit rules first (951)."""
    code = str(isic).strip().split(".")[0]
    if not code.isdigit():
        return "Other"
    code = code.zfill(2) if len(code) < 2 else code
    for digits in sorted(smap["digits"].unique(), reverse=True):
        if len(code) < digits:
            continue
        c = int(code[:digits])
        hit = smap[(smap["digits"] == digits) & (smap["isic_from"] <= c) & (smap["isic_to"] >= c)]
        if len(hit):
            return hit["group"].iloc[0]
    return "Other"


def size_class(emp, cuts):
    labels = [f"{a}-{b - 1}" for a, b in zip(cuts[:-1], cuts[1:])] + [f"{cuts[-1]}+"]
    out = pd.cut(emp, bins=list(cuts) + [np.inf], right=False, labels=labels)
    return out.astype(object).where(out.notna(), "missing")


def age_class(age, cuts):
    labels = [f"{a}-{b - 1}" for a, b in zip(cuts[:-1], cuts[1:])] + [f"{cuts[-1]}+"]
    out = pd.cut(age, bins=list(cuts) + [np.inf], right=False, labels=labels)
    return out.astype(object).where(out.notna(), "missing")


def ai_user(df, items, s):
    """AI user = yes to any listed item (Table A B.4). Blank handling is a switch."""
    block = df[items].apply(pd.to_numeric, errors="coerce")
    any_yes = (block == 1).any(axis=1)
    all_blank = block.isna().all(axis=1)
    some_blank = block.isna().any(axis=1)
    ai = any_yes.astype(float)
    if s["ai_all_blank"] == "drop":
        ai[all_blank] = np.nan
    if s["ai_any_yes_with_blanks"] == "drop":
        ai[some_blank & ~all_blank] = np.nan
    return ai


def register_weights(df, register, s):
    """Post-stratification by 2-digit sector x size class: register count / sample count (choice c)."""
    key = ["isic2", "size"]
    reg = register.copy()
    reg["isic2"] = reg["isic"].astype(str).str[:2]
    reg["size"] = size_class(reg["emp"], s["size_classes"])
    pop = reg.groupby(key).size().rename("N")
    smp = df.groupby(key).size().rename("n")
    w = (pop / smp).rename("w")
    return df.join(w, on=key)["w"]


def prepare(df, spec, s, smap, register=None):
    df = df.copy()
    for col in ["firm_id", "year", "emp", "turnover", "isic"]:
        if col not in df.columns:
            sys.exit(f"{spec['country']}: column {col} missing from the firm file")
    items = [c.strip() for c in spec["ai_items"].split(",")]
    for c in items:
        if c not in df.columns:
            sys.exit(f"{spec['country']}: AI item {c} missing from the firm file")
    if spec.get("years"):
        keep = [int(y) for y in str(spec["years"]).split(",")]
        df = df[df["year"].isin(keep)]
    df = df[df["emp"] >= s["min_employees"]]
    df["isic"] = df["isic"].astype(str)
    df["isic2"] = df["isic"].str[:2]
    df["sector"] = [broad_sector(x, smap) for x in df["isic"]]
    df["size"] = size_class(df["emp"], s["size_classes"])
    df["agec"] = age_class(df["age"], s["age_classes"]) if "age" in df.columns else "missing"
    df["ai"] = ai_user(df, items, s)
    mode = s["weights_default"]
    if mode == "as_country":
        mode = "survey" if str(spec["weighted"]).lower() == "yes" else "none"
    if mode == "survey":
        wc = spec["weight_col"]
        if wc not in df.columns:
            sys.exit(f"{spec['country']}: weight column {wc} missing")
        df["w"] = pd.to_numeric(df[wc], errors="coerce")
    elif mode == "register":
        if register is None:
            sys.exit(f"{spec['country']}: register weights asked and no register given")
        df["w"] = register_weights(df, register, s)
    else:
        df["w"] = 1.0
    df.attrs["weighted"] = mode != "none"
    return df


def shares(df, by, s):
    d = df[df["ai"].notna() & df["w"].notna()]
    g = d.groupby(by)
    out = pd.DataFrame({
        "n_firms": g.size(),
        "n_users": g["ai"].sum().astype(int),
        "share": g.apply(lambda x: np.average(x["ai"], weights=x["w"]), include_groups=False),
    }).reset_index()
    small = (out["n_firms"] < s["min_cell_firms"]) | (out["n_users"] < s["min_cell_users"])
    out.loc[small, ["share"]] = np.nan
    out["suppressed"] = small
    # counts of a suppressed cell do not leave the office either
    out.loc[small, ["n_firms", "n_users"]] = np.nan
    return out


def wls_hc1(y, X, w):
    """Weighted least squares with HC1 robust standard errors (Stata: regress y x [pw=w], robust)."""
    W = w / w.mean()
    XtWX = X.T @ (X * W[:, None])
    inv = np.linalg.pinv(XtWX)
    beta = inv @ (X.T @ (W * y))
    e = y - X @ beta
    meat = (X * (W * e)[:, None]).T @ (X * (W * e)[:, None])
    n, k = X.shape
    V = inv @ meat @ inv * n / (n - k)
    return beta, np.sqrt(np.diag(V))


def productivity(df, s):
    d = df[df["ai"].notna() & df["w"].notna()].copy()
    if s["drop_nonpositive_turnover"]:
        d = d[d["turnover"] > 0]
    d = d[d["emp"] > 0]
    d["lp"] = np.log(d["turnover"] / d["emp"])
    d["sec_fe"] = d["isic"].str[: s["sector_fe_digits"]]
    blocks = [pd.Series(1.0, index=d.index, name="const"), d["ai"].rename("AI")]
    names = ["size", "agec", "sec_fe"] + (["year"] if d["year"].nunique() > 1 else [])
    for c in names:
        dm = pd.get_dummies(d[c].astype(str), prefix=c, drop_first=True, dtype=float)
        blocks.append(dm)
    X = pd.concat(blocks, axis=1)
    X = X.loc[:, X.abs().sum() > 0]
    beta, se = wls_hc1(d["lp"].to_numpy(float), X.to_numpy(float), d["w"].to_numpy(float))
    res = pd.DataFrame({"term": X.columns, "coef": beta, "se": se})
    res = res[res["term"].isin(["AI"]) | res["term"].str.startswith("size_")]
    res["n_obs"] = len(d)
    return res


def run_country(firm_file, spec, settings_path, sector_map_path, out_dir, register_file=None):
    s = load_settings(settings_path)
    smap = load_sector_map(sector_map_path)
    if not os.path.exists(firm_file):
        sys.exit(f"firm file missing: {firm_file}")
    raw = pd.read_csv(firm_file, dtype={"isic": str})
    reg = pd.read_csv(register_file, dtype={"isic": str}) if register_file else None
    df = prepare(raw, spec, s, smap, reg)
    os.makedirs(out_dir, exist_ok=True)
    sec = shares(df, "sector", s)
    sec = sec[sec["sector"] != "Other"]
    sec.to_csv(os.path.join(out_dir, "share_by_sector.csv"), index=False)
    shares(df, "size", s).to_csv(os.path.join(out_dir, "share_by_size.csv"), index=False)
    productivity(df, s).to_csv(os.path.join(out_dir, "productivity.csv"), index=False)
    meta = {"country": spec["country"], "year": str(spec.get("years", "")), "weighted": bool(df.attrs["weighted"]),
            "n_firms_10plus": int(len(df)), "n_ai_answered": int(df["ai"].notna().sum()),
            "settings": s}
    with open(os.path.join(out_dir, "metadata.json"), "w") as f:
        json.dump(meta, f, indent=1)
    return out_dir
