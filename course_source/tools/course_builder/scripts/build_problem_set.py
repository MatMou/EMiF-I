"""Build the problem set and the solution set of a week from one body file.

Usage:
    python build_problem_set.py --body week03/_build/problems_body.tex \
        --outdir week03 --week 3 --title "Portfolio variance" \
        --code "[COURSE CODE]" --name "[COURSE NAME]"

Writes weekNN_problem_set.tex and weekNN_solutions.tex (standalone, with
the body inlined), copies coursestyle.sty into outdir if needed, and
compiles both with compile_tex.sh. If the body contains a \\cite command,
a bibliography from outdir/references.bib is added.
"""
import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets", "latex")

DEFAULT_AUTHOR = (r"Mathis Mourey\thanks{The Hague University of Applied Sciences "
                  r"(THUAS), The Hague, The Netherlands; Universit\'e Grenoble Alpes, "
                  r"Grenoble, France.}")

INSTRUCTIONS = {
    False: (r"\noindent This problem set practises the lecture notes of week %s. "
            r"Show every step of your work. Data problems use the workbook "
            r"\texttt{week%s\_data.xlsx}; each problem names the sheet it uses."),
    True: (r"\noindent Worked solutions to the problem set of week %s. Equation "
           r"numbers refer to the lecture notes. Numerical answers are computed "
           r"from \texttt{week%s\_data.xlsx}; final answers are highlighted."),
}


def fill(template, values):
    for key, value in values.items():
        template = template.replace(f"%%{key}%%", value)
    return template


def build_one(template, body, args, solutions, nn):
    bib = r"\bibliography{references}" if r"\cite" in body else ""
    values = {
        "SOLOPTION": "solutions" if solutions else "",
        "COURSECODE": args.code,
        "COURSENAME": args.name,
        "WEEK": str(args.week),
        "DOCTYPE": "Solution set" if solutions else "Problem set",
        "TITLE": args.title,
        "AUTHOR": args.author,
        "DATE": args.date,
        "INSTRUCTIONS": INSTRUCTIONS[solutions] % (args.week, nn),
        "BODY": body.strip(),
        "BIBLIOGRAPHY": bib,
    }
    name = f"week{nn}_{'solutions' if solutions else 'problem_set'}.tex"
    path = os.path.join(args.outdir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(fill(template, values))
    return path


def compile_tex(path):
    script = os.path.join(HERE, "compile_tex.sh")
    result = subprocess.run(["bash", script, path], capture_output=True, text=True)
    print(result.stdout.strip())
    return result.returncode


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--body", required=True)
    p.add_argument("--outdir", required=True)
    p.add_argument("--week", type=int, required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--code", default="[COURSE CODE]")
    p.add_argument("--name", default="[COURSE NAME]")
    p.add_argument("--author", default=DEFAULT_AUTHOR)
    p.add_argument("--date", default=dt.date.today().strftime("%B %Y"))
    args = p.parse_args()

    nn = f"{args.week:02d}"
    os.makedirs(args.outdir, exist_ok=True)
    sty = os.path.join(args.outdir, "coursestyle.sty")
    if not os.path.exists(sty):
        shutil.copy(os.path.join(ASSETS, "coursestyle.sty"), sty)
    with open(os.path.join(ASSETS, "problem_set_template.tex"), encoding="utf-8") as f:
        template = f.read()
    with open(args.body, encoding="utf-8") as f:
        body = f.read()

    codes = []
    for solutions in (False, True):
        path = build_one(template, body, args, solutions, nn)
        codes.append(compile_tex(path))
    sys.exit(1 if any(codes) else 0)


if __name__ == "__main__":
    main()
