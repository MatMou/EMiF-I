#!/usr/bin/env python3
"""Compile the PDFs and execute the notebooks of the course.

Works on a copy of the sources in course_source/out, so the sources stay unchanged. Each week folder follows
the layout of the course-builder skill (weekNN_lecture_notes.tex, _build/case_study.py, _build/solve.py,
_build/problems_body.tex, weekNN_data.xlsx). For every week: executed notebook (which writes numbers.tex,
figures/ and tables/), solution numbers, lecture notes, problem set and solution set. The section and
equation numbers that the website needs are written to out/weekNN/labels.json.

Usage:
    python build_course.py                 all weeks
    python build_course.py --weeks 3 7     selected weeks
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from config import ACADEMIC_YEAR, BRANCH, COURSE, COURSE_CODE, POLICIES, REPOSITORY

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
OUT = ROOT / "out"
CB = TOOLS / "course_builder" / "scripts"
SETUP_CELL = '''# %%
# Outside the course folder (for example in Google Colab), this cell downloads the workbook of the week.
import os
import urllib.request

if not os.path.exists("{name}"):
    urllib.request.urlretrieve("https://raw.githubusercontent.com/{repo}/{branch}/course_source/weeks/week{n}/{name}", "{name}")

'''
ARCH_CELL = '''# %%
# Google Colab does not include the arch package; install it if it is missing.
import importlib.util
import subprocess
import sys

if importlib.util.find_spec("arch") is None:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "arch"], check=True)

'''


def fill_placeholders(folder):
    """Insert course code, academic year and policies in the copies, or remove their placeholders."""
    for path in folder.glob("*.tex"):
        text = path.read_text(encoding="utf-8")
        text = text.replace("[COURSE CODE] " + COURSE, (COURSE_CODE + " " + COURSE).strip()).replace("[COURSE CODE]", COURSE_CODE)
        text = text.replace(", [ACADEMIC YEAR]", (", " + ACADEMIC_YEAR) if ACADEMIC_YEAR else "").replace("[ACADEMIC YEAR]", ACADEMIC_YEAR)
        if all(POLICIES.values()):
            for key, value in POLICIES.items():
                text = text.replace(f"[POLICY: {key}]", value)
        else:
            text = re.sub(r"\\section\{Organisation and policies\}.*?(?=\\bibliography)", "", text, flags=re.S)
        path.write_text(text, encoding="utf-8")
    style = folder / "coursestyle.sty"
    if style.exists() and not COURSE_CODE:
        style.write_text(style.read_text(encoding="utf-8").replace(r"\coursecode\ \coursename", r"\coursename"), encoding="utf-8")


def available_weeks():
    return sorted(int(p.name[4:]) for p in (ROOT / "weeks").glob("week[0-9][0-9]") if p.is_dir())


def run(command, cwd):
    """Run a command and stop with its output if it fails."""
    result = subprocess.run([str(c) for c in command], cwd=cwd, capture_output=True, text=True)
    if result.returncode or "ERROR" in result.stdout:
        raise RuntimeError(f"{' '.join(map(str, command))} failed in {cwd}\n{result.stdout[-3000:]}\n{result.stderr[-3000:]}")
    return result.stdout


def compile_tex(folder, name):
    """Compile one document with latexmk and return the numbers of its labels."""
    result = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"], cwd=folder,
                            capture_output=True, text=True, errors="replace")
    log = (folder / f"{name}.log").read_text(encoding="latin-1") if (folder / f"{name}.log").exists() else result.stdout
    if result.returncode:
        raise RuntimeError(f"{folder / name}.tex did not compile\n" + "\n".join(re.findall(r"^!.*(?:\n.*){0,4}", log, re.M))[:3000])
    if re.search(r"(Citation|Reference) `[^']*' .*undefined", log):
        raise RuntimeError(f"{folder / name}.tex has undefined references")
    aux = (folder / f"{name}.aux").read_text(encoding="latin-1")
    labels = {key: {"number": number} for key, number in re.findall(r"\\newlabel\{([^}@]+)\}\{\{([^{}]*)\}", aux)}
    for ending in ("aux", "bbl", "blg", "fdb_latexmk", "fls", "log", "out", "toc"):
        (folder / f"{name}.{ending}").unlink(missing_ok=True)
    return labels


def add_setup_cells(script, w):
    """Insert, after the first markdown cell, the cells that let the notebook run outside the course folder."""
    n = f"{w:02d}"
    text = script.read_text(encoding="utf-8")
    repo = os.environ.get("GITHUB_REPOSITORY", REPOSITORY)
    cells = (ARCH_CELL if re.search(r"^\s*(import|from)\s+arch\b", text, re.M) else "") + SETUP_CELL.format(name=f"week{n}_data.xlsx", repo=repo, branch=BRANCH, n=n)
    first = text.index("# %% [markdown]")
    second = text.index("# %%", first + 5)
    script.write_text(text[:second] + cells + text[second:], encoding="utf-8")


def build_week(w):
    n = f"{w:02d}"
    folder = OUT / f"week{n}"
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(ROOT / "weeks" / f"week{n}", folder)
    fill_placeholders(folder)
    add_setup_cells(folder / "_build" / "case_study.py", w)
    run([sys.executable, CB / "build_notebook.py", "_build/case_study.py", f"week{n}_case_study.ipynb", "--timeout", "3000"], folder)
    run([sys.executable, "_build/solve.py"], folder)
    labels = compile_tex(folder, f"week{n}_lecture_notes")
    (folder / "labels.json").write_text(json.dumps(labels, indent=0), encoding="utf-8")
    notes = (folder / f"week{n}_lecture_notes.tex").read_text(encoding="utf-8")
    title = re.search(r"\\textbf\{Week \d+: (.*?)\}\\\\", notes).group(1)
    run([sys.executable, CB / "build_problem_set.py", "--body", "_build/problems_body.tex", "--outdir", ".", "--week", str(w),
         "--title", title, "--code", COURSE_CODE, "--name", COURSE, "--date", f"Academic year {ACADEMIC_YEAR}" if ACADEMIC_YEAR else ""], folder)
    for name in ("problem_set", "solutions"):
        if not (folder / f"week{n}_{name}.pdf").exists():
            raise RuntimeError(f"week {w}: week{n}_{name}.pdf was not produced")
    for cache in folder.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    return w


def build_plan():
    folder = OUT / "plan"
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(ROOT / "plan", folder)
    fill_placeholders(folder)
    for name in ("syllabus", "learning_objectives", "course_plan"):
        compile_tex(folder, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--weeks", type=int, nargs="+", default=available_weeks())
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    build_plan()
    print("plan documents done", flush=True)
    with ProcessPoolExecutor(args.jobs) as pool:
        for w in pool.map(build_week, args.weeks):
            print(f"week {w} done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
