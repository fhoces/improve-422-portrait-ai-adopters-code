"""One command: python3 code/run_all.py <inputs folder> [<out folder>]

The inputs folder holds countries.tsv (one line a country: country, file, years, weighted, weight_col, ai_items,
and optionally register), the firm files it names, and sector_map.tsv (Table A B.5 of the paper, written from the
paper's PDF by code/sector_map_from_paper.py).
Each country is run on its own (as inside each statistical office), then the meta step assembles the outputs.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from country_run import run_country  # noqa: E402
from meta import assemble  # noqa: E402


def main(inputs, out):
    ctab = os.path.join(inputs, "countries.tsv")
    smap = os.path.join(inputs, "sector_map.tsv")
    if not os.path.exists(ctab):
        sys.exit(f"input missing: {ctab}")
    if not os.path.exists(smap):
        sys.exit(f"input missing: {smap}; write it with: python3 code/sector_map_from_paper.py <paper.pdf> {inputs}")
    countries = pd.read_csv(ctab, sep="\t", dtype=str).fillna("")
    dirs = []
    for _, spec in countries.iterrows():
        reg = os.path.join(inputs, spec["register"]) if spec.get("register") else None
        d = run_country(os.path.join(inputs, spec["file"]), spec.to_dict(), os.path.join(HERE, "settings.json"),
                        smap, os.path.join(out, "country", spec["country"]), reg)
        dirs.append(d)
    problems = assemble(dirs, os.path.join(out, "cross_country"))
    print(f"{len(dirs)} countries run; meta step problems: {problems or 'none'}")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "out")
    sys.exit(main(sys.argv[1], out))
