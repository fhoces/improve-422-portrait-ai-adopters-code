# Code for Figure 3, Figure 1 and Table A A.3 of Calvino and Fontanelli (2023), written from the paper

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/country_run.py`: what each statistical office would run on its own firm file (shares by sector and size class, baseline productivity regression, small cells blanked).
- `code/meta.py`: the step that assembles the country outputs into the tables behind Figure 3, Figure 1 and the AI row of Table A A.3. Nothing is pooled across countries.
- `code/run_all.py`: one command for all countries. `code/settings.json`: every open choice, with its place in the paper.
- `code/sector_map_from_paper.py`: reads the sector groups of Table A B.5 from the paper's PDF.
- `test/`: the maker of made-up files and the tests with planted errors. `out/`: outputs of one run on made-up files. No number there is a result of the study.
- `inputs/SOURCES.tsv`: the source of each input. `log/frozen.txt`: the choices written before any run.

The code has never run on the authors' data.
