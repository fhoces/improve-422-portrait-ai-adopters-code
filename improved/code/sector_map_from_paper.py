"""Write sector_map.tsv from Table A B.5 ("TIC" sectoral classification, page 86) of the paper's PDF.

Usage: python3 code/sector_map_from_paper.py <paper.pdf> <inputs folder>
The paper: Calvino and Fontanelli (2023), OECD STI Working Paper 2023/02, https://doi.org/10.1787/0fb79bb9-en.
The groups are the authors' own grouping of ISIC Rev.4 divisions, so they are read from their file, not typed here.
Output columns: group, isic_from, isic_to, digits (2 for a division, 3 for a group such as 951).
"""
import os
import re
import sys

import fitz  # PyMuPDF


def read_table(pdf):
    for page in fitz.open(pdf):
        text = page.get_text()
        if "Table A B.5" in text and "Group of sectors" in text:
            body = text.split("Sector code (ISIC rev.4)")[1]
            lines = [x.strip() for x in body.splitlines() if x.strip()]
            rows = []
            for name, codes in zip(lines[0::2], lines[1::2]):
                if not re.fullmatch(r"[\d\s,;-]+", codes):
                    sys.exit(f"Table A B.5: unexpected line '{codes}' after '{name}'")
                for part in re.split(r"[;,]", codes):
                    a, _, b = part.strip().partition("-")
                    rows.append((name, int(a), int(b or a), len(a)))
            return rows
    sys.exit(f"Table A B.5 not found in {pdf}")


def main(pdf, folder):
    if not os.path.exists(pdf):
        sys.exit(f"paper missing: {pdf} (download it from https://doi.org/10.1787/0fb79bb9-en)")
    rows = read_table(pdf)
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, "sector_map.tsv")
    with open(out, "w") as f:
        f.write("group\tisic_from\tisic_to\tdigits\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(f"{len(rows)} lines written to {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python3 code/sector_map_from_paper.py <paper.pdf> <inputs folder>")
    main(*sys.argv[1:])
