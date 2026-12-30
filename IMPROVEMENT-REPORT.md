# Improvement report: A portrait of AI adopters across countries

| | |
|---|---|
| Study | A portrait of AI adopters across countries: Firm characteristics, assets' complementarities and productivity |
| Authors | Flavio Calvino and Luca Fontanelli, 2023 |
| Version used | OECD Science, Technology and Industry Working Paper 2023/02, https://doi.org/10.1787/0fb79bb9-en |
| Census score before | 2 of 6: code not published (the AI diffuse program, a common statistical code of the OECD, is named with no address); firm data confidential in each of the 11 countries |
| Census score after | 3 of 6: code written from the paper, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.49 dollars at API list prices: 1.91 for the searches, the code and its checks and 2.58 for the second check and this repository |

## 1. Summary
The authors' program and the firm surveys it runs on are not public. This improvement adds a program written from the paper's own description: a country run that turns one firm-level survey file into the shares of AI users by broad sector (Figure 3), by size class (Figure 1) and the baseline productivity regression (Table A A.3), and a cross-country step that assembles the country outputs. It was tested only on made-up files, so it shows how the main figure is computed, not that the printed values can be reached.

## 2. What the authors published
The paper names the program ("The AI diffuse program runs in a Stata environment", Box 2, page 25) and describes its steps, with no address for the code. Each country's survey is confidential and run inside its statistical office (Section 3.2, page 23). Searched on 28 December 2026: GitHub repositories and code by the names "AI diffuse", "aidiffuse", "ai-diffuse OECD" and the authors' names (nothing related); the 50 public repositories of the OECD on GitHub (none about this project); DataCite (no deposit); a web search (copies of the paper, a VoxEU column and slides, no code). The OECD page of the follow-up report "Digital technology diffusion in the age of AI" (2026) refuses automated access and was not read. The census search of December 2026 had found no package either.

## 3. What was improved
A country run (`code/country_run.py`). It keeps firms with 10 or more persons employed, marks a firm as an AI user when it answers yes to any AI item of its survey (Table A B.4), groups sectors as in Table A B.5, and computes the share of AI users by broad sector and by size class, weighted where the survey has weights (eight countries in Table A B.3) and unweighted otherwise (Germany and Korea). Cells under a minimum number of firms are blanked before anything leaves the country. It also runs the baseline productivity regression of Figure 8: log turnover per person employed on AI use, size and age classes, 2-digit sector and year effects, weighted where weights exist, with robust standard errors.

A cross-country step (`code/meta.py`). It reads each country's output, checks that no small cell is visible, and assembles the tables behind Figure 3, Figure 1 and the AI row of Table A A.3. The paper pools nothing across countries: each country is its own panel, and so here.

Settings (`code/settings.json`). Every choice the paper leaves open is a named switch with its place in the paper. The sector groups of Table A B.5 are the authors' own grouping of ISIC Rev.4 divisions, not a standard classification. They are read from page 86 of the paper's PDF by `code/sector_map_from_paper.py` and are not typed into the code.

Made-up files and tests (`test/`). Three made-up countries shaped as Table A B.3 describes the surveys: an ICT-usage survey with weights and seven AI items with blanks, an innovation panel from 5 persons with no weights, and an establishment survey of large units with no weights and a small hotel cell.

## 4. How it was checked
All on made-up files, by the builder. 44 checks pass. The shares by sector equal a separate computation written with plain loops and its own copy of the sector groups. The weighted shares of the made-up ICT survey fall within four standard errors of the made-up population's shares. The AI coefficient and its robust standard error equal those of the statsmodels package to 8 and 6 decimals, and in the unweighted made-up panel the coefficient is within 3 standard errors of the premium built into the file (0.127 against 0.15, standard error 0.047). Seven planted errors were each caught: micro firms kept, weights ignored in the shares, code 951 left out of Information and Communication, code 68 put with Professional activities, blank AI items read as no, the regression without weights, and no suppression of small cells. A second run from a clean copy gave the same files byte for byte.

A second check by a new agent, on the same day, first wrote its own version of the shares by sector and of the regression from the paper alone. On the made-up files it gave the same 22 shares and the same three AI coefficients and standard errors (differences below one in a billion). It planted three errors of its own: shares weighted by employment and size classes closed on the wrong side were caught; a wrong key in the register weights was not, since no made-up country uses a register. It then tested the register weights on a made-up register: they equal its own post-stratification. The sector groups were typed from page 86 until this check; they are now read from the paper's PDF, with the same result.

## 5. What it does not do
It was never run on the authors' data, and no printed value of the paper is reproduced or tested. It does not hold the authors' program, which also computes adoption regressions, productivity classes, co-occurrence tables and instrumental-variable regressions (Box 2); those are not built. Deflation and PPP adjustment are not built, although Table A B.3 (page 82) says productivity was deflated in all ten countries. With one survey year and 2-digit sector effects, a deflator by 2-digit sector or a broader group would not change the AI coefficient; with several years (Denmark) it could. Weights computed from a business register are built as one possible method but not tested. The conversion of Japanese and Korean sector codes to ISIC is not printed in the paper and is not built. Japan's proxy (machine learning in place of AI) is a matter of which survey item a country names, not code.

## 6. Choices the paper does not state
How blank AI items count (default: a firm with every item blank is left out; one yes makes a user). The minimum cell size for suppression (default 3 firms). How weights are computed from a business register when a survey has none (default: not used; option: register count over sample count by 2-digit sector and size class). The robust standard errors (HC1, the Stata default, since the program runs in Stata). Firms with no positive turnover are left out of the regression only. The full list with places in the paper is in `out/choices.tsv`.

## 7. How to get the data
The firm surveys are held by the statistical offices and research institutes listed under Figure 3 (for example, the ICT usage surveys of Belgium, Denmark, France, Italy and Portugal, the Mannheim Innovation Panel, the KOF Enterprise Panel, and the Korean Survey of Business Activities). Access is by application to each holder, usually on site or through a secure remote centre; the French survey is listed under CASD access reference 10.34724/CASD.49.3251.V1 (Table A B.2). None was obtained in this improvement. The repository holds no data, only a program that writes made-up files.

## 8. How to run it
From the folder `improved/`. Python 3.11 with pandas 2.2, numpy 1.26 and statsmodels 0.14 (tests only). Made-up files: `python3 test/make_fake.py test/fake_inputs`. PyMuPDF 1.27 to read the sector groups from the paper. Sector groups: `python3 code/sector_map_from_paper.py <paper.pdf> <inputs folder>`. All steps: `python3 code/run_all.py <inputs folder> [<out folder>]`, where the inputs folder holds `countries.tsv` (one line a country: file, years, weighted, weight column, AI items), the firm files and `sector_map.tsv`. Tests with planted errors: `python3 test/test_all.py out` (about a minute).

## 9. Files
`code/` holds the country run, the cross-country step, the driver, the settings and the reader of the sector groups of Table A B.5. `inputs/` holds the list of sources; the sector groups are written there from the paper. `test/` holds the maker of made-up files and the tests. `out/` holds `checks.txt`, `choices.tsv` and the outputs on made-up files. `log/frozen.txt` holds the plan written before any result.
