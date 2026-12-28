#!/usr/bin/env bash
# Compile one LaTeX file with latexmk and report problems (course-builder).
# Usage: bash compile_tex.sh path/to/file.tex
# Prints errors, undefined references or citations, overfull boxes, the
# page count, and removes auxiliary files. Exit code 1 on failure.
set -u
if [ $# -ne 1 ]; then echo "usage: compile_tex.sh file.tex"; exit 2; fi
f="$1"
dir=$(cd "$(dirname "$f")" && pwd)
base=$(basename "$f" .tex)
cd "$dir" || exit 2

latexmk -pdf -interaction=nonstopmode -halt-on-error "$base.tex" > /dev/null 2>&1
status=$?
log="$base.log"
if [ $status -ne 0 ]; then
  echo "ERROR: $base.tex did not compile."
  grep -n -A4 "^!" "$log" | head -40
  grep -n "I couldn't open\|Warning--" "$base.blg" 2>/dev/null | head -10
  exit 1
fi

problems=$(grep -E "undefined|multiply defined|Overfull \\\\hbox \([0-9]{2,}" "$log" | sort -u)
if [ -n "$problems" ]; then
  echo "WARNINGS in $base.log:"
  echo "$problems" | head -30
fi
grep "Warning--" "$base.blg" 2>/dev/null | head -10

pages=$(pdfinfo "$base.pdf" 2>/dev/null | awk '/^Pages/{print $2}')
echo "OK: $dir/$base.pdf ($pages pages)"
latexmk -c "$base.tex" > /dev/null 2>&1
rm -f "$base.bbl" "$base.run.xml" "$base.synctex.gz"
exit 0
