# Improvement of "A portrait of AI adopters across countries: Firm characteristics, assets' complementarities and productivity" (Calvino and Fontanelli)

OECD Science, Technology and Industry Working Paper 2023/02.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the country run behind Figure 3 (share of AI users by broad sector), Figure 1 (by size class) and the baseline
productivity regression of Figure 8 and Table A A.3, and for the step that assembles the country outputs. It was tested on made-up files only and
has never run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1787/0fb79bb9-en. The authors' program (the AI diffuse program, run in Stata) is not public. Section 2 of the
  report lists the places searched.
- **The sector groups** of Table A B.5 (page 86 of the paper): read from the paper's PDF by `improved/code/sector_map_from_paper.py`.
- **The firm surveys** (confidential, by application to each holder): the ICT usage surveys of Belgium, Denmark, France, Italy and Portugal, the
  Israeli Survey on ICT uses and Cyber Defence in Businesses, the Mannheim Innovation Panel (Germany), the Japanese National Innovation Survey, the
  Korean Survey of Business Activities and the KOF Enterprise Panel (Switzerland). The French survey is listed under CASD access reference
  https://doi.org/10.34724/CASD.49.3251.V1 (Table A B.2 of the paper).

## Running

Python 3 with pandas, numpy, PyMuPDF, and statsmodels for the tests. From `improved/`:

    python3 test/test_all.py out                                   # made-up files, checks and planted errors, about a minute
    python3 code/sector_map_from_paper.py <paper.pdf> <inputs folder>
    python3 code/run_all.py <inputs folder> [<out folder>]         # needs the country files and countries.tsv, see the report

The layout of the country files and of `countries.tsv` is in section 8 of the report and at the top of `improved/code/country_run.py`.
