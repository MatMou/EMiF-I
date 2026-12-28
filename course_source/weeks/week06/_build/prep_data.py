"""Builds the clean CSV files of Week 6 from the downloaded sources.
Usage: python prep_data.py RAW_DIR
Inputs in RAW_DIR: 48_Industry_Portfolios_Daily.csv and F-F_Research_Data_Factors_daily.csv (French library),
h15.zip (Federal Reserve H.15 data download), fed_openmarket.htm and fed_openmarket_archive.htm (Federal Reserve
Board, 'Open Market Operations', target federal funds rate changes)."""
import sys, re, html, zipfile
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd

raw = sys.argv[1]
import os
if not os.path.exists(f"{raw}/48_Industry_Portfolios_Daily.csv"):
    zipfile.ZipFile(f"{raw}/ind48d.zip").extractall(raw)      # the French library ships the file zipped

def french_section(path, start_marker, ncols_expected=None):
    rows, header, on = [], None, False
    for line in open(path):
        if start_marker in line:
            on = True; continue
        if on and header is None and line.startswith(","):
            header = [h.strip() for h in line.strip().split(",")[1:]]; continue
        if on and header is not None:
            parts = [p.strip() for p in line.split(",")]
            if not (parts[0].isdigit() and len(parts[0]) == 8):
                break
            rows.append([pd.to_datetime(parts[0], format="%Y%m%d")] + [float(x) for x in parts[1:]])
    d = pd.DataFrame(rows, columns=["date"] + header)
    return d.replace([-99.99, -999.0], np.nan)

ind = french_section(f"{raw}/48_Industry_Portfolios_Daily.csv", "Average Value Weighted Returns -- Daily")
ind.to_csv(f"{raw}/ind48_vw_daily.csv", index=False, date_format="%Y-%m-%d")
ff = french_section(f"{raw}/F-F_Research_Data_Factors_daily.csv", "This file was created")
ff.to_csv(f"{raw}/ff3_daily.csv", index=False, date_format="%Y-%m-%d")
print("industries", ind.shape, ind.date.min().date(), ind.date.max().date(), "| factors", ff.shape)

# H.15: 3-month T-bill (secondary market), 2-year and 10-year constant maturity yields, daily
want = {"RIFSGFSM03_N.B": "tb3m", "RIFLGFCY02_N.B": "y2", "RIFLGFCY10_N.B": "y10"}
xml = zipfile.ZipFile(f"{raw}/h15.zip").read("H15_data.xml")
root = ET.fromstring(xml); out = {}
for s in root.iter():
    if s.tag.endswith("Series") and s.attrib.get("SERIES_NAME") in want:
        vals = {}
        for o in s:
            if o.tag.endswith("Obs") and o.attrib.get("OBS_STATUS", "A") == "A":
                vals[o.attrib["TIME_PERIOD"]] = float(o.attrib["OBS_VALUE"])
        out[want[s.attrib["SERIES_NAME"]]] = pd.Series(vals)
h = pd.DataFrame(out); h.index = pd.to_datetime(h.index); h = h.sort_index().rename_axis("date").reset_index()
h.to_csv(f"{raw}/h15_daily.csv", index=False, date_format="%Y-%m-%d")
print("H.15", h.shape, h.date.min().date(), h.date.max().date(), h.notna().sum().to_dict())

# Target federal funds rate changes
rows = []
for fn in ("fed_openmarket.htm", "fed_openmarket_archive.htm"):
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", open(f"{raw}/{fn}", encoding="utf-8-sig").read())))
    for m in re.finditer(r"(\d{4}) Date Increase Decrease Level \(%\)(.*?)Back to", t):
        yr = int(m.group(1))
        for e in re.finditer(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2})\s*\*?\s+(\.\.\.|\d+)\s+(\.\.\.|[\d-]+)\s+([\d.]+(?:-[\d.]+)?)", m.group(2)):
            mon, day, inc, dec, lev = e.groups()
            up = 0 if inc in ("...", "0") else int(inc)
            dn = 0 if dec in ("...", "0") else int(dec.split("-")[-1])
            rows.append({"effective_date": pd.Timestamp(f"{mon} {day} {yr}"), "change_bp": up - dn, "level": lev})
tg = pd.DataFrame(rows).drop_duplicates().sort_values("effective_date").reset_index(drop=True)
tg.to_csv(f"{raw}/fed_target_changes.csv", index=False, date_format="%Y-%m-%d")
print("target changes", len(tg), tg.effective_date.min().date(), tg.effective_date.max().date())
