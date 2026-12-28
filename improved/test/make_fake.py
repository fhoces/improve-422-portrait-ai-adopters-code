"""Made-up firm files for testing only. Never data of any country.

Three made-up countries, shaped as Table A B.3 of the paper describes the surveys:
  EU  an ICT-usage survey (Eurostat model): firms of 10+ (a few rows under 10 by later employment), stratified by
      size with weights, seven AI items with blanks, year 2020.
  DE  an innovation panel: firms from 5 persons, no weights, one AI question, part of the sectors only, 2018.
  KR  establishments of 50+ plus small traders, no weights, one AI question, 2019; two hotels only (a small cell).
A made-up population is drawn first; the population share of AI users by broad sector is saved as the truth.
Usage: python3 test/make_fake.py <out folder> [seed]
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))

# 4-digit codes used to draw sectors (made up; spread over the groups of Table A B.5 and a few outside them)
CODES = {
    "manu": ["1011", "1071", "2011", "2511", "2620", "2910", "3511", "3700"],
    "cons": ["4120", "4321"],
    "trade": ["4511", "4690", "4711"],
    "trans": ["4941", "5210", "5320"],
    "accom": ["5510", "5610"],
    "ict": ["5821", "6110", "6201", "6311", "9511"],
    "prof": ["6910", "7112", "7220", "7311"],
    "admin": ["6810", "7711", "8121"],
    "other": ["6419", "8610"],
}
P_AI = {"manu": .06, "cons": .03, "trade": .05, "trans": .04, "accom": .03, "ict": .28, "prof": .16, "admin": .05, "other": .07}
GROUP = {"manu": "Manufacturing & Utilities", "cons": "Construction", "trade": "Wholesale & Retail",
         "trans": "Transport & Storage", "accom": "Accommodation & Food", "ict": "Information & Communication",
         "prof": "Professional & Scientific Activities", "admin": "Administrative & Real Estate", "other": "Other"}
SIZE_CUTS = [10, 20, 50, 250]
SIZE_MULT = [1.0, 1.4, 2.2, 3.5]


def size_idx(emp):
    return np.searchsorted(SIZE_CUTS, emp, side="right") - 1


def population(rng, n, groups, emp_min, premium_by_size):
    g = rng.choice(groups, size=n, p=None)
    code = np.array([rng.choice(CODES[x]) for x in g])
    emp = np.floor(emp_min + rng.pareto(1.1, n) * 8).astype(int)
    emp = np.minimum(emp, 20000)
    si = np.clip(size_idx(np.maximum(emp, 10)), 0, 3)
    p = np.minimum(np.array([P_AI[x] for x in g]) * np.array(SIZE_MULT)[si], 0.9)
    ai = (rng.random(n) < p).astype(int)
    age = rng.integers(0, 40, n).astype(float)
    sector_eff = {k: rng.normal(0, .3) for k in CODES}
    prem = np.array(premium_by_size)[si]
    lp = 11 + np.array([sector_eff[x] for x in g]) + 0.08 * si + 0.004 * age + prem * ai + rng.normal(0, .6, n)
    turnover = np.round(np.exp(lp) * emp, 0)
    return pd.DataFrame({"g": g, "isic": code, "emp": emp, "si": si, "ai_true": ai, "age": age, "turnover": turnover})


def truth(pop, country):
    d = pop[(pop["emp"] >= 10) & (pop["g"] != "other")]
    t = d.groupby("g")["ai_true"].mean().rename("share_pop").reset_index()
    t["sector"] = t["g"].map(GROUP)
    t["country"] = country
    return t[["country", "sector", "share_pop"]]


def make_eu(rng):
    pop = population(rng, 60000, list(P_AI), 6, [0.05, 0.10, 0.25, 0.45])
    frame = pop[pop["emp"] >= 10].copy()
    rate = np.array([0.05, 0.08, 0.20, 1.0])[frame["si"]]
    frame["strat"] = frame["g"] + "_" + frame["si"].astype(str)
    take = rng.random(len(frame)) < rate
    smp = frame[take].copy()
    nh = smp.groupby("strat").size()
    Nh = frame.groupby("strat").size()
    smp["wgt"] = smp["strat"].map(Nh / nh)
    # employment at survey time differs from the frame: about 3 percent now under 10
    shrink = rng.random(len(smp)) < 0.03
    smp.loc[shrink, "emp"] = rng.integers(5, 10, shrink.sum())
    items = ["ai_textmining", "ai_speech", "ai_nlg", "ai_image", "ai_ml", "ai_rpa", "ai_autonomous"]
    block = np.zeros((len(smp), 7))
    for i, u in enumerate(smp["ai_true"].to_numpy()):
        if u:
            block[i, rng.choice(7, rng.integers(1, 4), replace=False)] = 1
    block = pd.DataFrame(block, columns=items, index=smp.index)
    allblank = rng.random(len(smp)) < 0.08
    block.loc[allblank, :] = np.nan
    users = (smp["ai_true"] == 1).to_numpy() & ~allblank
    for i in np.where(users & (rng.random(len(smp)) < 0.10))[0]:
        zeros = np.where(block.iloc[i].to_numpy() == 0)[0]
        if len(zeros):
            block.iloc[i, zeros[0]] = np.nan
    smp = pd.concat([smp, block], axis=1)
    smp.loc[rng.random(len(smp)) < 0.05, "age"] = np.nan
    smp.loc[rng.random(len(smp)) < 0.01, "turnover"] = np.nan
    smp["year"] = 2020
    smp["firm_id"] = rng.permutation(len(smp)) + 100000
    cols = ["firm_id", "year", "emp", "turnover", "isic", "age"] + items + ["wgt"]
    return smp.sort_values("firm_id")[cols], truth(pop, "EU"), ",".join(items)


def make_de(rng):
    groups = ["manu", "trade", "trans", "ict", "prof", "admin", "other"]
    pop = population(rng, 40000, groups, 5, [0.15] * 4)
    # the panel covers part of the sectors only (Table A B.3): no construction, retail or hotels
    smp = pop.sample(3000, random_state=int(rng.integers(1e9))).copy()
    smp.loc[smp["g"] == "trade", "isic"] = "4690"
    smp["ai_use"] = smp["ai_true"].astype(float)
    smp.loc[rng.random(len(smp)) < 0.04, "ai_use"] = np.nan
    smp["year"] = 2018
    smp["firm_id"] = np.arange(len(smp)) + 1
    return smp[["firm_id", "year", "emp", "turnover", "isic", "age", "ai_use"]], truth(pop, "DE"), "ai_use"


def make_kr(rng):
    pop = population(rng, 30000, list(P_AI), 50, [0.15] * 4)
    smp = pop[pop["g"] != "accom"].sample(4950, random_state=int(rng.integers(1e9))).copy()
    hotels = pop[pop["g"] == "accom"].head(2).copy()
    traders = population(rng, 400, ["trade"], 10, [0.15] * 4)
    traders = traders[traders["emp"] < 50]
    smp = pd.concat([smp, hotels, traders])
    smp["ai_use"] = smp["ai_true"].astype(float)
    smp["year"] = 2019
    smp["firm_id"] = np.arange(len(smp)) + 1
    return smp[["firm_id", "year", "emp", "turnover", "isic", "age", "ai_use"]], truth(pop, "KR"), "ai_use"


def main(out, seed=422):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    rows, truths = [], []
    for name, fn, year, weighted, wcol in [("EU", make_eu, "2020", "yes", "wgt"),
                                           ("DE", make_de, "2018", "no", ""),
                                           ("KR", make_kr, "2019", "no", "")]:
        df, t, items = fn(rng)
        f = f"{name}_{year}.csv"
        df.to_csv(os.path.join(out, f), index=False)
        rows.append({"country": name, "file": f, "years": year, "weighted": weighted, "weight_col": wcol,
                     "ai_items": items, "register": ""})
        truths.append(t)
    pd.DataFrame(rows).to_csv(os.path.join(out, "countries.tsv"), sep="\t", index=False)
    pd.concat(truths).to_csv(os.path.join(out, "truth.csv"), index=False)
    # The made-up files get the test's own copy of the sector groups of Table A B.5 (page 86), so that the tests
    # do not need the paper. The real runs read the groups from the paper with code/sector_map_from_paper.py.
    fixture_map = [("Manufacturing & Utilities", 10, 39, 2), ("Construction", 41, 43, 2), ("Wholesale & Retail", 45, 47, 2),
                   ("Transport & Storage", 49, 53, 2), ("Accommodation & Food", 55, 56, 2),
                   ("Information & Communication", 58, 63, 2), ("Information & Communication", 951, 951, 3),
                   ("Professional & Scientific Activities", 69, 75, 2), ("Administrative & Real Estate", 68, 68, 2),
                   ("Administrative & Real Estate", 77, 82, 2)]
    pd.DataFrame(fixture_map, columns=["group", "isic_from", "isic_to", "digits"]).to_csv(
        os.path.join(out, "sector_map.tsv"), sep="\t", index=False)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 422)
