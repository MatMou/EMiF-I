# Empirical Methods in Finance I: Design, Data and Inference

A twelve-week master's course by Mathis Mourey, published as a static website with GitHub Pages. Each week has lecture notes, a problem set, a solution set, an Excel workbook and an executed Jupyter notebook with a study case. Weeks 1 to 10 are complete; weeks 11 and 12 are planned in the course plan and appear in the schedule as "in preparation". The materials follow the layout of the course-builder skill, as in Empirical Methods in Finance II.

## Repository layout

| Path | Contents |
|---|---|
| `docs/` | The published website (HTML, PDFs, workbooks, notebooks). |
| `course_source/plan/` | Syllabus, learning objectives and course plan (LaTeX), `references.bib` and `coursestyle.sty`. |
| `course_source/weeks/weekNN/` | `weekNN_lecture_notes.tex`, `weekNN_problem_set.tex`, `weekNN_solutions.tex`, `references.bib`, `coursestyle.sty`, `weekNN_data.xlsx`, `weekNN_case_study.ipynb`, `numbers.tex`, `solution_numbers.tex`, `figures/`, `tables/`, and `_build/`: `case_study.py` (source of the notebook), `solve.py` (numbers of the solutions), `problems_body.tex` (problems and solutions in one file) and `make_data.py` with the scripts that downloaded the data. |
| `course_source/tools/config.py` | Course code, academic year, policies, repository name, week titles, summaries and readings. |
| `course_source/tools/` | `build_course.py` runs the notebooks and compiles the PDFs with the course-builder scripts in `course_builder/`; `build_site.py` generates `docs/`. |
| `course_source/tools/site_assets/` | Style sheet (colour palette at the top), script, icon and home-page animation. `make_hero_gif.py` redraws the animation from the Week 1 workbook (it needs `ffmpeg`). |

## Publishing on GitHub Pages

1. Create a new public repository on GitHub named `Empirical-Methods-in-Finance-I`, without a README. For another name or account, first change `REPOSITORY` in `course_source/tools/config.py` and rebuild (see below), because the notebooks download their workbook from that address.
2. On GitHub, open **Settings > Pages** and set **Source** to *GitHub Actions*.
3. From this folder, commit and push the files:
   ```
   git init
   git add -A
   git commit -m "Publish course site"
   git branch -M main
   git remote add origin https://github.com/MatMou/Empirical-Methods-in-Finance-I.git
   git push -u origin main
   ```
4. The workflow in `.github/workflows/deploy.yml` rebuilds the course (about ten minutes) and publishes it at `https://matmou.github.io/Empirical-Methods-in-Finance-I/`. Follow its progress in the **Actions** tab.

Without git, the files can be uploaded through the browser (**Add file > Upload files**) in six batches of fewer than 100 files each, as described in `HOW_TO_UPLOAD.md` of the upload package. The course archive (`docs/downloads/`, 45 MB) is not uploaded, because the browser accepts files of at most 25 MB; the workflow builds it on every push.

If a rebuild fails, run the workflow by hand (**Actions > Build and deploy course site > Run workflow**) with *Recompile PDFs and re-run notebooks* unchecked. It then publishes the committed `docs/` folder, without the course archive if that was not committed.

## Rebuilding after edits

Every push to `main` rebuilds the site. To build it on your own computer, you need a TeX distribution with `latexmk`, `pandoc`, `poppler-utils` and Python 3.12 or later.

```
pip install -r requirements.txt
cd course_source/tools
python build_course.py              # or: python build_course.py --weeks 3 7
python build_site.py --repo ../..   # regenerates docs/
```

Commit the regenerated `docs/` folder: "Open in Google Colab" opens the notebooks from it. The course has no code and runs in the academic year 2026-2027 (`COURSE_CODE` and `ACADEMIC_YEAR` in `config.py`). The policies of the syllabus are left out of the site until `POLICIES` in `config.py` is filled in.

## Adding weeks 11 and 12

Build the week with the course-builder skill from the course plan, and put its folder in `course_source/weeks/week11/` with the same layout as the other weeks. The build finds the folder by itself, and the week page replaces the "in preparation" entry. Titles, summaries and readings are already in `config.py`.

## Solution sets

The site publishes the solution sets by default. `python build_site.py --repo ../.. --no-answers` leaves them out; so does a manual run of the workflow with *Publish solution sets* unchecked. The next push publishes them again. In both cases the solutions remain readable in `course_source/weeks/weekNN/` (`weekNN_solutions.tex`, `_build/problems_body.tex`), because the repository is public. To withhold them from students, keep `course_source/` in a private repository and publish only `docs/` built with `--no-answers`.

## Data

The sheet `README` of each workbook states whether data are real or simulated, with their source and date of retrieval. Real data come from the Kenneth R. French Data Library, Robert Shiller's data page, the U.S. Securities and Exchange Commission, Amit Goyal's data page, FRED, the Board of Governors of the Federal Reserve System, global-q.org and Open Source Asset Pricing. Rights remain with these sources. Check their terms of use before publishing the workbooks, in particular those of the Kenneth R. French Data Library, whose files carry a copyright notice (weeks 1, 2, 3, 5, 6, 7 and 8), and of the VIX, which belongs to Cboe and is included in the Week 5 workbook. CRSP and Compustat are not used: Week 2 simulates a market with their file structure.

The scripts in `_build/` that built the workbooks document how the data were made. The build does not run them, and the raw downloads they produced are not in the repository. The SEC download scripts send a User-Agent header; replace `Your Name your.email@example.org` with your own name and address before running them, as the SEC requires.
