#!/usr/bin/env python3
"""Build the GitHub Pages site for the course.

Reads the materials compiled by build_course.py in course_source/out and writes a static site to
<repo>/docs. The layout follows the sites of the Investment Strategies and Systemic Risk courses.
Weeks of config.WEEKS without compiled materials are listed in the schedule as "in preparation".

Usage:
    python build_site.py --repo /path/to/repo [--no-answers]
"""
import argparse
import html
import json
import math
import re
import shutil
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from config import AUTHOR, BLURBS, COURSE, PARTS, READINGS, SIGNS, TAGLINE, WEEKS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
BIB = ROOT / "plan" / "references.bib"
ASSETS = Path(__file__).resolve().parent / "site_assets"
NUMBER_WORDS = {10: "ten", 11: "eleven", 12: "twelve"}
LENGTH = NUMBER_WORDS.get(len(WEEKS), str(len(WEEKS)))
READY = sorted(w for w in WEEKS if (OUT / f"week{w:02d}" / "labels.json").exists())

KATEX_MACROS = r"""{"\\E":"\\mathbb{E}","\\Var":"\\operatorname{Var}","\\Cov":"\\operatorname{Cov}","\\1":"\\mathbf{1}","\\bm":"\\boldsymbol{#1}"}"""


# --------------------------------------------------------------------------- LaTeX helpers

def number_macros(folder):
    """Macros with the computed values that the notebook writes to output/numbers.tex."""
    return (folder / "numbers.tex").read_text(encoding="utf-8") + "\n\\newcommand{\\E}{\\mathbb{E}}\n"


def replace_references(text, labels):
    def ref(m):
        entry = labels.get(m.group(1))
        return f"{entry['number']} of the lecture notes" if entry else "of the lecture notes"

    text = re.sub(r"\\eqref\{([^}]+)\}", lambda m: f"({labels[m.group(1)]['number']}) of the lecture notes", text)
    text = re.sub(r"~?\\ref\{([^}]+)\}", lambda m: " " + ref(m), text)
    return re.sub(r"\\label\{[^}]*\}", "", text)


def pandoc(text, *options, bib=BIB):
    result = subprocess.run(["pandoc", "-f", "latex", "-t", "html", "--katex", "--wrap=none", "--citeproc", f"--bibliography={bib}", *options],
                            input=text, capture_output=True, text=True, check=True)
    if "not found" in result.stderr:
        raise RuntimeError(result.stderr)
    return result.stdout


def clean_fragment(text):
    """Remove floats, boxes and layout commands that have no place on a web page."""
    text = re.sub(r"\\begin\{(figure|table)\*?\}.*?\\end\{\1\*?\}", "", text, flags=re.S)
    text = re.sub(r"\\begin\{(checkbox|errorbox)\}.*?\\end\{\1\}", "", text, flags=re.S)
    text = re.sub(r"\\(medskip|smallskip|bigskip|noindent|clearpage|newpage)\b", "", text)
    return text.strip()


def latex_to_html(fragment, labels, macros, bib):
    text = clean_fragment(replace_references(fragment, labels))
    text = re.sub(r"\\begin\{enumerate\}\[[^\]]*\]", r"\\begin{enumerate}", text)
    return pandoc(macros + "\n" + text, "-M", "suppress-bibliography=true", bib=bib).strip()


def reference_list(keys):
    """Core readings as list items, formatted from the bibliography of the course."""
    items = []
    for key in keys:   # one by one, so that the order is kept and no author is replaced by a dash
        entry = re.search(r'<div id="ref-[^"]*" class="csl-entry"[^>]*>(.*?)</div>', pandoc(r"\nocite{" + key + "}"), re.S)
        if not entry:
            raise RuntimeError(f"reference {key} is missing in {BIB}")
        items.append(f"<li>{entry.group(1).strip()}</li>")
    return "".join(items)


def section_text(tex, title):
    rest = tex.split(r"\section{" + title + "}", 1)[1]
    end = re.search(r"\\section\*?\{|\\bibliographystyle\{|\\bibliography\{", rest)
    return rest[: end.start()].strip()


def strip_p(fragment):
    return re.sub(r"^<p>|</p>\s*$", "", fragment.strip())


def numbered_paragraphs(text):
    """Turn paragraphs that start with "1.", "2.", ... into an enumerate environment."""
    items = re.split(r"\n\s*\n(?=\s*\d+\.\s)", "\n\n" + text.strip())
    items = [re.sub(r"^\s*\d+\.\s*", "", i).strip() for i in items if i.strip()]
    if len(items) < 2:
        return text
    return "\\begin{enumerate}\n" + "\n".join(r"\item " + i for i in items) + "\n\\end{enumerate}"


def parse_notes(w):
    n = f"{w:02d}"
    folder = OUT / f"week{n}"
    tex = (folder / f"week{n}_lecture_notes.tex").read_text(encoding="utf-8")
    labels = json.loads((folder / "labels.json").read_text(encoding="utf-8"))
    macros = number_macros(folder)

    def convert(fragment):
        return latex_to_html(fragment, labels, macros, folder / "references.bib")

    subtitle = re.search(r"\\title\{.*?\\\\\[[^\]]*\]\s*\\large\s+(.*?)\}\s*\\author", tex, re.S).group(1).strip()
    block = re.search(r"\\begin\{objectives\}(.*?)\\end\{objectives\}", tex, re.S).group(1)
    items = [i.strip() for i in re.split(r"\\item\s+", block.split(r"\end{enumerate}")[0])[1:]]
    sections = re.findall(r"\\section\{((?:[^{}]|\{[^{}]*\})+)\}", tex)
    body = sections[0]
    case = re.split(r"\\subsection\*?\{", section_text(tex, body))[0]   # the case as stated, without the worked material that follows
    paragraphs = re.split(r"\n\s*\n", case)
    if paragraphs[0].lstrip().startswith("This section"):
        case = "\n\n".join(paragraphs[1:])
    topics = [s for s in sections if s not in ("Key lessons", "Questions for discussion")]
    return {
        "subtitle": strip_p(convert(subtitle)),
        "objectives": [strip_p(convert(s)) for s in items],
        "topics": [strip_p(convert(s)) for s in topics],
        "case": convert(case),
        "lessons": convert(section_text(tex, "Key lessons")),
        "questions": convert(numbered_paragraphs(section_text(tex, "Questions for discussion"))),
    }


# --------------------------------------------------------------------------- file helpers

def pdf_pages(path):
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", out)
    return int(m.group(1)) if m else 0


def human_size(path):
    size = path.stat().st_size
    return f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size / 1e3:.0f} kB"


# --------------------------------------------------------------------------- widgets

SIGN_TEXT = {
    "estimand": ("sampling distribution", "Method of the week: an estimator, whose estimates scatter around the quantity it targets."),
    "compound": ("compounding", "Method of the week: compounding, which separates the average return from the growth of wealth."),
    "cluster": ("clustered data", "Method of the week: standard errors for observations that arrive in correlated clusters."),
    "predict": ("prediction", "Method of the week: a predictive regression, judged against the historical mean out of sample."),
    "volatility": ("volatility clustering", "Method of the week: a model of conditional variance, for returns whose size comes in waves."),
    "event": ("event", "Method of the week: an event study, which measures returns around a dated piece of news."),
    "sort": ("portfolio sort", "Method of the week: a portfolio sort, which ranks stocks on a characteristic and compares the extremes."),
    "zoo": ("multiple testing", "Method of the week: a test threshold that accounts for the number of factors tried."),
    "within": ("fixed effects", "Method of the week: fixed effects, which compare each firm with itself."),
    "did": ("difference-in-differences", "Method of the week: difference-in-differences, which uses a control group as the counterfactual."),
    "iv": ("instrument", "Method of the week: an instrument, which moves the regressor and affects the outcome through it alone."),
    "logit": ("discrete outcome", "Method of the week: a model of the probability of a binary outcome such as default."),
}


def glyph(sign, cls="glyph", scale=1.0):
    """Small chart of the method of the week, drawn on a 44 by 28 grid."""
    if sign == "estimand":
        curve = " L".join(f"{x} {25 - 19 * math.exp(-(((x - 22) / 7) ** 2) / 2):.1f}" for x in range(4, 41))
        dots = "".join(f'<circle class="g-dot" cx="{x}" cy="26.5" r="1.3"/>' for x in (12, 16, 19, 21, 23, 24, 27, 31))
        body = f'<path class="g-main" d="M{curve}"/><path class="g-accent" d="M22 2 V25"/>{dots}'
    elif sign == "compound":
        curve = " L".join(f"{x} {26 - 22 * (math.exp((x - 3) / 38 * 2.2) - 1) / (math.exp(2.2) - 1):.1f}" for x in range(3, 42))
        body = f'<path class="g-axis" d="M2 26.5 H42"/><path class="g-accent" d="M3 26 L41 16"/><path class="g-main" d="M{curve}"/>'
    elif sign == "cluster":
        body = ""
        for cx, cy in ((9, 18), (22, 9), (35, 19)):
            body += f'<ellipse class="g-dash" cx="{cx}" cy="{cy}" rx="7" ry="6"/>'
            body += "".join(f'<circle class="g-node" cx="{cx + dx}" cy="{cy + dy}" r="1.6"/>' for dx, dy in ((-3, -1), (1, -3), (2, 2), (-1, 3), (3, -0.5)))
    elif sign == "predict":
        pts = [(4, 14), (8, 19), (11, 9), (15, 16), (18, 12), (22, 21), (25, 10), (29, 15), (32, 18), (36, 8), (40, 13)]
        body = '<path class="g-dash" d="M2 14 H42"/>' + "".join(f'<circle class="g-dot" cx="{x}" cy="{y}" r="1.5"/>' for x, y in pts)
        body += '<path class="g-main" d="M3 17 L41 11"/>'
    elif sign == "volatility":
        amp = [1, 1.5, 1, 2, 6, 9, 7, 10, 5, 3, 2, 1.5, 1, 2, 1, 4, 6, 3, 1.5, 1]
        path = " L".join(f"{3 + i * 2} {14 + (a if i % 2 else -a):.1f}" for i, a in enumerate(amp))
        body = f'<path class="g-axis" d="M2 14 H42"/><path class="g-main" d="M{path}"/>'
    elif sign == "event":
        body = ('<path class="g-dash" d="M22 2 V27"/><path class="g-axis" d="M2 20 H42"/>'
                '<path class="g-main" d="M3 20 L8 19.5 L13 20.5 L18 20 L21 19 L23 9 L27 8 L32 8.5 L37 7.5 L41 8"/>')
    elif sign == "sort":
        body = '<path class="g-axis" d="M2 26.5 H42"/>'
        for i, h in enumerate((6, 9, 11, 14, 19)):
            body += f'<rect class="{"g-buffer" if i == 4 else "g-node"}" x="{4 + i * 8}" y="{26 - h}" width="6" height="{h}"/>'
    elif sign == "zoo":
        curve = [(x, 25 - 20 * math.exp(-(((x - 18) / 6.5) ** 2) / 2)) for x in range(2, 43)]
        tail = " L".join(f"{x} {y:.1f}" for x, y in curve if x >= 31)
        path = " L".join(f"{x} {y:.1f}" for x, y in curve)
        body = (f'<path class="g-buffer" d="M31 25 L{tail} L42 25 Z"/><path class="g-axis" d="M2 25.5 H42"/>'
                f'<path class="g-main" d="M{path}"/><path class="g-dash" d="M31 3 V26"/>')
    elif sign == "within":
        body = "".join(f'<path class="g-main" d="M{x} {y} l9 -6"/>' for x, y in ((3, 25), (17, 18), (31, 11)))
        body += '<path class="g-accent" d="M4 9 L40 21"/>'
    elif sign == "did":
        body = ('<path class="g-dash" d="M24 2 V27"/><path class="g-axis" d="M2 26.5 H42"/>'
                '<path class="g-accent" d="M3 20 L24 15 L41 11"/><path class="g-main" d="M3 13 L24 8 L41 15"/>')
    elif sign == "iv":
        nodes = [(5, 14, "g-buffer"), (22, 14, "g-node"), (39, 14, "g-node")]
        body = '<path class="g-main" d="M9 14 H17 M14 11 L17.5 14 L14 17 M26 14 H34 M31 11 L34.5 14 L31 17"/>'
        body += '<path class="g-dash" d="M22 4 C30 2 37 6 39 9"/>'
        body += "".join(f'<circle class="{c}" cx="{x}" cy="{y}" r="3.6"/>' for x, y, c in nodes)
    else:   # logit
        curve = " L".join(f"{x} {25 - 21 / (1 + math.exp(-(x - 22) / 3.5)):.1f}" for x in range(2, 43))
        dots = "".join(f'<circle class="g-dot" cx="{x}" cy="{y}" r="1.3"/>' for x, y in ((5, 26), (10, 26), (15, 26), (21, 26), (24, 3), (29, 3), (34, 3), (39, 3), (19, 3), (27, 26)))
        body = f'{dots}<path class="g-main" d="M{curve}"/>'
    label = SIGN_TEXT[sign][0].capitalize()
    return (f'<svg class="{cls}" viewBox="0 0 44 28" width="{44 * scale:g}" height="{28 * scale:g}" role="img" '
            f'aria-label="{label}"><title>{label}</title>{body}</svg>')


# --------------------------------------------------------------------------- page chrome

def page(title, body, depth=0, description="", active=""):
    up = "../" * depth
    nav = [("Schedule", f"{up}index.html#schedule", "schedule"),
           ("Syllabus", f"{up}syllabus.html", "syllabus"),
           ("Materials", f"{up}index.html#materials", "materials")]
    nav_html = "".join(f'<a href="{href}"' + (' aria-current="page"' if key == active else "") + f">{label}</a>" for label, href, key in nav)
    desc = html.escape(description or f"A {LENGTH}-week master's course on empirical research methods in finance: research design, data and inference.")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{desc}">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600&family=Spectral:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="wordmark" href="{up}index.html">{html.escape(COURSE)}</a>
    <nav aria-label="Main">{nav_html}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-inner">
    <p><strong>{html.escape(COURSE)}: {html.escape(TAGLINE)}</strong><br>{html.escape(AUTHOR)}. {LENGTH.capitalize()} weeks of lecture notes, problem sets, solution sets, workbooks and Python notebooks.</p>
    <p>Simulated data are labelled as simulated in every document. The sheet README of each workbook names the source of the real data, whose rights remain with their owners.</p>
  </div>
</footer>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script>
window.KATEX_MACROS = {KATEX_MACROS};
</script>
<script defer src="{up}assets/site.js"></script>
</body>
</html>
"""


# --------------------------------------------------------------------------- pages

def schedule_row(w):
    text = f"""<span class="week-num" aria-hidden="true">{w}</span>
    <span class="week-text"><span class="week-title"><span class="visually-hidden">Week {w}: </span>{html.escape(WEEKS[w])}{'' if w in READY else '<span class="tag">In preparation</span>'}</span>
    <span class="week-blurb">{html.escape(BLURBS[w])}</span></span>
    {glyph(SIGNS[w])}"""
    if w in READY:
        return f'<li class="week-row">\n  <a class="week-link" href="weeks/week{w:02d}.html">\n    {text}\n  </a>\n</li>'
    return f'<li class="week-row pending">\n  <div class="week-link">\n    {text}\n  </div>\n</li>'


def build_index(archive):
    rows = []
    for part, weeks in PARTS:
        rows.append(f'<section class="part"><h3>{html.escape(part)}</h3><ol class="weeks" start="{weeks[0]}">{"".join(schedule_row(w) for w in weeks)}</ol></section>')
    lenses = [
        ("Estimand", "Which population quantity does the number measure, and does it answer the question asked? Three correct equity premia can differ by two percentage points."),
        ("Sample", "How was the sample built, and what does each filter do to the estimate? Survivorship, look-ahead and breakpoints can create a premium that does not exist."),
        ("Inference", "Does the standard error match the dependence in the data, and how many specifications were tried before this one? Both decide what a t statistic means."),
        ("Identification", "Which assumption turns a coefficient into an effect, and what would have to be true for the result to be spurious? A control group is only as good as its parallel trend."),
    ]
    lens_html = "".join(f'<div class="lens"><h3>{t}</h3><p>{d}</p></div>' for t, d in lenses)
    legend = "".join(f"<span>{glyph(s, 'glyph inline', 0.68)} {SIGN_TEXT[s][0]}</span>" for s in dict.fromkeys(SIGNS.values()))
    pending = [w for w in WEEKS if w not in READY]
    pending_note = (f" Weeks {', '.join(map(str, pending[:-1]))} and {pending[-1]} are in preparation." if len(pending) > 1
                    else f" Week {pending[0]} is in preparation." if pending else "")
    body = f"""
<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-text">
      <h1>{html.escape(COURSE)}</h1>
      <p class="hero-sub">A {LENGTH}-week master's course on producing and evaluating empirical evidence in finance: how a sample is built, what a standard error means, and when a coefficient can be read as an effect.</p>
      <div class="actions">
        <a class="button primary" href="weeks/week01.html">Start with Week 1</a>
        <a class="button" href="syllabus.html">Read the syllabus</a>
      </div>
    </div>
    <figure class="hero-art">
      <picture>
        <source srcset="assets/premium.png" media="(prefers-reduced-motion: reduce)">
        <img class="hero-figure" src="assets/premium.gif" width="1080" height="800" alt="Animated chart of one dollar invested in US stocks and in Treasury bills from 1926 to 2026, with the estimated equity premium and its confidence interval narrowing as the sample grows">
      </picture>
    </figure>
  </div>
</section>

<section class="facts" aria-label="Course at a glance">
  <div class="wrap">
    <dl class="fact-grid">
      <div><dt>Level</dt><dd>Master's in finance</dd></div>
      <div><dt>Length</dt><dd>{LENGTH.capitalize()} weeks, with one session of three hours per week: lecture and Python lab</dd></div>
      <div><dt>Each week</dt><dd>Lecture notes, a problem set with Excel data, a solution set and a study-case notebook</dd></div>
      <div><dt>Prerequisites</dt><dd>Introductory econometrics, introductory asset pricing and basic Python</dd></div>
    </dl>
  </div>
</section>

<section class="lenses-section">
  <div class="wrap">
    <h2>Four questions asked of every empirical result</h2>
    <div class="lenses">{lens_html}</div>
  </div>
</section>

<section id="schedule" class="schedule">
  <div class="wrap">
    <div class="schedule-head">
      <h2>Schedule</h2>
      <p class="legend">The small chart beside each week shows its main method: {legend}</p>
    </div>
    {"".join(rows)}
  </div>
</section>

<section id="materials" class="materials">
  <div class="wrap materials-grid">
    <div>
      <h2>Using the materials</h2>
      <p>Read the lecture notes before each session. They develop the method of the week around a study case with real data, and estimators are first checked on simulated data in which the true value is known. The problem set uses the Excel workbook of the week, whose lab sheets compute the main estimators by formula. The notebook works the study case from the same workbook and produces every number, table and figure of the notes.</p>
      <p>Notebooks need Python 3.12 or later with numpy, pandas, scipy, statsmodels, matplotlib and openpyxl; Week 5 adds arch. You can view them online, download them, or open them in Google Colab from each week's page.{pending_note}</p>
    </div>
    <div class="download-panel">
      <h3>Download everything</h3>
      <p>All PDFs, LaTeX sources, workbooks and notebooks in one archive.</p>
      <a class="button primary" href="downloads/{archive.name}">Download the course archive ({human_size(archive)})</a>
      <p class="small"><a href="syllabus.html">Syllabus</a> &middot; <a href="materials/00_course_syllabus.pdf">Syllabus PDF</a></p>
    </div>
  </div>
</section>
"""
    return page(COURSE, body, active="schedule")


def material_item(href, label, meta, kind):
    return f'<li class="mat mat-{kind}"><a href="{href}">{label}</a><span class="meta">{meta}</span></li>'


def build_week(w, data, folder, answers):
    title, n = WEEKS[w], f"{w:02d}"
    rel = f"../materials/week{n}"
    notes, pset, sols = (folder / f"week{n}_{x}.pdf" for x in ("lecture_notes", "problem_set", "solutions"))
    book, nb, src = folder / f"week{n}_data.xlsx", folder / f"week{n}_case_study.ipynb", folder / f"week{n}_sources.zip"
    items = [material_item(f"{rel}/{notes.name}", "Lecture notes", f"PDF, {pdf_pages(notes)} pages", "pdf"),
             material_item(f"{rel}/{pset.name}", "Problem set", f"PDF, {pdf_pages(pset)} pages", "pdf")]
    if answers:
        items.append(material_item(f"{rel}/{sols.name}", "Solution set", f"PDF, {pdf_pages(sols)} pages", "pdf"))
    items.append(material_item(f"{rel}/{book.name}", "Data workbook", f"Excel, {human_size(book)}", "xlsx"))
    nb_items = [
        material_item(f"../notebooks/week{n}.html", "View the notebook", "Rendered with outputs", "view"),
        material_item(f"{rel}/{nb.name}", "Download notebook", f"Jupyter, {human_size(nb)}", "ipynb"),
        f'<li class="mat mat-colab" data-colab="docs/materials/week{n}/{nb.name}" hidden><a href="#">Open in Google Colab</a><span class="meta">Runs in the browser</span></li>',
    ]
    src_items = [material_item(f"{rel}/{src.name}", "LaTeX and Python sources", f"ZIP, {human_size(src)}", "tex"),
                 material_item(f"{rel}/week{n}_lecture_notes.tex", "Notes source", "LaTeX", "tex")]
    part = next(p for p, ws in PARTS if w in ws)
    objectives = "".join(f"<li>{o}</li>" for o in data["objectives"])
    topics = "".join(f"<li>{s}</li>" for s in data["topics"])
    i = READY.index(w)
    prev_link = f'<a class="pager prev" href="week{READY[i - 1]:02d}.html"><span>Previous</span>Week {READY[i - 1]}: {html.escape(WEEKS[READY[i - 1]])}</a>' if i > 0 else "<span></span>"
    next_link = f'<a class="pager next" href="week{READY[i + 1]:02d}.html"><span>Next</span>Week {READY[i + 1]}: {html.escape(WEEKS[READY[i + 1]])}</a>' if i + 1 < len(READY) else "<span></span>"
    body = f"""
<div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Course</a> <span aria-hidden="true">/</span> <a href="../index.html#schedule">{html.escape(part)}</a> <span aria-hidden="true">/</span> <span>Week {w}</span></nav>
  <header class="week-header">
    <span class="big-num" aria-hidden="true">{w}</span>
    <div>
      <h1><span class="visually-hidden">Week {w}: </span>{html.escape(title)}</h1>
      <p class="week-lede">{data["subtitle"]}</p>
    </div>
  </header>
  <div class="week-layout">
    <article class="week-main prose">
      <h2>Learning objectives</h2>
      <p>After this week you can:</p>
      <ol class="objectives">{objectives}</ol>
      <h2>Study case</h2>
      {data["case"]}
      <h2>Topics in the lecture notes</h2>
      <ol class="topics">{topics}</ol>
      <h2>Key lessons</h2>
      <div class="lessons">{data["lessons"]}</div>
      <h2>Core readings</h2>
      <ul class="refs">{reference_list(READINGS[w])}</ul>
      <h2>Questions for discussion</h2>
      {data["questions"]}
    </article>
    <aside class="week-side" aria-label="Materials for week {w}">
      <div class="side-block">
        <h2>Materials</h2>
        <ul class="mats">{"".join(items)}</ul>
      </div>
      <div class="side-block">
        <h2>Study-case notebook</h2>
        <ul class="mats">{"".join(nb_items)}</ul>
      </div>
      <div class="side-block quiet">
        <h2>Sources</h2>
        <ul class="mats">{"".join(src_items)}</ul>
      </div>
      <div class="side-block quiet shape">
        {glyph(SIGNS[w], "glyph large", 2)}
        <p>{SIGN_TEXT[SIGNS[w]][1]}</p>
      </div>
    </aside>
  </div>
  <nav class="pagers" aria-label="Week navigation">{prev_link}{next_link}</nav>
</div>
"""
    return page(f"Week {w}: {title} | {COURSE}", body, depth=1, description=f"Week {w} of {COURSE}: {BLURBS[w]}")


def build_syllabus():
    tex = (OUT / "plan" / "syllabus.tex").read_text(encoding="utf-8")
    tex = tex.split(r"\thispagestyle{plain}", 1)[1].split(r"\bibliography{", 1)[0]
    tex = re.sub(r"\\begin\{longtable\}", r"\\begin{tabular}", tex).replace(r"\end{longtable}", r"\end{tabular}").replace(r"\endhead", "")
    tex = tex.replace(r"\begin{small}", "").replace(r"\end{small}", "").replace(r"\begin{objectives}", "").replace(r"\end{objectives}", "")
    tex = re.sub(r"\\begin\{table\}\[H\]\s*\\centering", "", tex).replace(r"\end{table}", "")
    tex = re.sub(r"\\begin\{tabularx\}\{\\linewidth\}\{((?:[^{}]|\{[^{}]*\})*)\}", lambda m: r"\begin{tabular}{" + m.group(1).replace("@{}", "").replace("Y", "l") + "}", tex)
    tex = tex.replace(r"\end{tabularx}", r"\end{tabular}").replace(r"\small", "")
    tex = re.sub(r"\\begin\{enumerate\}\[[^\]]*\]", r"\\begin{enumerate}", tex)
    body_html = pandoc(tex + "\n\\section{References}\n", "--shift-heading-level-by=1").strip()
    body_html = body_html.replace("<ol>", '<ol class="clo">', 1)
    body_html = body_html.replace("<table>", '<div class="table-scroll"><table>').replace("<table ", '<div class="table-scroll"><table ').replace("</table>", "</table></div>")
    body_html = body_html.replace('<div id="refs"', '<div id="refs" class="refs"')
    previous = ""

    def author(m):   # write the authors in full where the citation style abbreviates repeated authors with dashes
        nonlocal previous
        entry = m.group(2).lstrip()
        if entry.startswith("\u2014\u2014\u2014"):
            entry = previous + entry[3:]
        previous = re.match(r"(.*?)\. (?:\d{4}|n\.d\.)", entry, re.S).group(1)
        return m.group(1) + entry

    body_html = re.sub(r'(<div id="ref-[^"]*" class="csl-entry"[^>]*>)(.*?)(?=</div>)', author, body_html, flags=re.S)
    pdf = OUT / "plan" / "syllabus.pdf"
    body = f"""
<div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Course</a> <span aria-hidden="true">/</span> <span>Syllabus</span></nav>
  <header class="week-header syllabus-header">
    <div>
      <h1>Syllabus</h1>
      <p class="week-lede">Purpose, learning outcomes, assessment, data and the weekly schedule with its readings. <a href="materials/00_course_syllabus.pdf">Download the PDF</a> ({pdf_pages(pdf)} pages).</p>
    </div>
  </header>
  <article class="prose syllabus">{body_html}</article>
</div>
"""
    return page(f"Syllabus | {COURSE}", body, active="syllabus")


def notebook_page(w, notebook, target):
    name = target.stem + ".tmp"
    subprocess.run(["jupyter", "nbconvert", "--to", "html", "--template", "lab", "--output", name, "--output-dir", str(target.parent), str(notebook)],
                   check=True, capture_output=True)
    tmp = target.parent / f"{name}.html"
    content = tmp.read_text(encoding="utf-8")
    tmp.unlink()
    bar = (f'<div style="position:sticky;top:0;z-index:100;background:#1F3864;color:#fff;'
           f'font:500 15px/1.4 \'Public Sans\',system-ui,sans-serif;padding:10px 20px;display:flex;'
           f'gap:24px;flex-wrap:wrap;align-items:center">'
           f'<a href="../weeks/week{w:02d}.html" style="color:#fff">Back to Week {w}: {html.escape(WEEKS[w])}</a>'
           f'<a href="../materials/week{w:02d}/{notebook.name}" style="color:#E5EBF4">Download .ipynb</a></div>')
    content = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + bar, content, count=1)
    content = re.sub(r"<title>.*?</title>", f"<title>Week {w} study case | {COURSE}</title>", content, count=1, flags=re.S)
    target.write_text(content, encoding="utf-8")


def source_files(w, answers):
    """Files, relative to out/weekNN, that rebuild the week with the course-builder scripts (workbook and notebook excluded)."""
    folder = OUT / f"week{w:02d}"
    n = f"{w:02d}"
    keep = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if path.is_dir() or rel.name == "labels.json" or rel.parts[0] == "_build" and len(rel.parts) > 1 and rel.parts[1] == "output":
            continue
        if rel.name in (f"week{n}_data.xlsx", f"week{n}_case_study.ipynb") or len(rel.parts) == 1 and rel.suffix == ".pdf":
            continue
        if not answers and (rel.name.startswith(f"week{n}_solutions") or rel.name in ("problems_body.tex", "solve.py", "solution_numbers.tex")):
            continue
        keep.append(rel)
    return keep


def copy_materials(w, docs, answers):
    source, n = OUT / f"week{w:02d}", f"{w:02d}"
    target = docs / "materials" / f"week{n}"
    target.mkdir(parents=True)
    names = ["lecture_notes", "problem_set"] + (["solutions"] if answers else [])
    for name in names:
        for ext in ("pdf", "tex"):
            shutil.copy(source / f"week{n}_{name}.{ext}", target)
    shutil.copy(source / f"week{n}_data.xlsx", target)
    shutil.copy(source / f"week{n}_case_study.ipynb", target)
    with zipfile.ZipFile(target / f"week{n}_sources.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for rel in source_files(w, answers):
            z.write(source / rel, f"week{n}/{rel}")
    return target


def write_archive(path, docs):
    """Archive with the syllabus and, for each week, its materials with the sources unpacked beside them."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(docs / "materials" / "00_course_syllabus.pdf", "syllabus.pdf")
        for w in READY:
            name = f"week{w:02d}"
            for f in sorted((docs / "materials" / name).iterdir()):
                if f.suffix == ".zip":
                    with zipfile.ZipFile(f) as inner:
                        for item in inner.infolist():
                            if not (item.filename.endswith(".tex") and Path(item.filename).parent.name == name and (docs / "materials" / name / Path(item.filename).name).exists()):
                                z.writestr(item, inner.read(item))
                else:
                    z.write(f, f"{name}/{f.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=str(ROOT.parent))
    parser.add_argument("--no-answers", action="store_true", help="leave the solution sets out of the website")
    args = parser.parse_args()
    answers = not args.no_answers
    docs = Path(args.repo).resolve() / "docs"
    if docs.exists():
        shutil.rmtree(docs)
    for sub in ("weeks", "notebooks", "materials", "downloads"):
        (docs / sub).mkdir(parents=True)
    shutil.copytree(ASSETS, docs / "assets")
    (docs / ".nojekyll").touch()
    shutil.copy(OUT / "plan" / "syllabus.pdf", docs / "materials" / "00_course_syllabus.pdf")

    folders = {w: copy_materials(w, docs, answers) for w in READY}
    archive = docs / "downloads" / "empirical-methods-in-finance-1-course.zip"
    write_archive(archive, docs)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda w: notebook_page(w, folders[w] / f"week{w:02d}_case_study.ipynb", docs / "notebooks" / f"week{w:02d}.html"), READY))
        parsed = dict(zip(READY, pool.map(parse_notes, READY)))
    for w in READY:
        (docs / "weeks" / f"week{w:02d}.html").write_text(build_week(w, parsed[w], folders[w], answers), encoding="utf-8")
    (docs / "index.html").write_text(build_index(archive), encoding="utf-8")
    (docs / "syllabus.html").write_text(build_syllabus(), encoding="utf-8")
    missing = ('<div class="wrap prose notfound"><h1>Page not found</h1><p>The page you asked for does not exist. Go to the '
               '<a href="index.html">course home page</a> or the <a href="index.html#schedule">schedule</a>.</p></div>')
    (docs / "404.html").write_text(page(f"Page not found | {COURSE}", missing), encoding="utf-8")
    print(f"site written to {docs}")


if __name__ == "__main__":
    main()
