"""Builds week06_data.xlsx from the clean CSV files written by prep_data.py.
Usage: python make_data.py RAW_DIR OUT.xlsx"""
import sys, hashlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import LineChart, Reference

raw, out = sys.argv[1], sys.argv[2]
START = "1990-01-01"
F = "Arial"; norm = Font(name=F); bold = Font(name=F, bold=True); title = Font(name=F, bold=True, size=14)
grey = Font(name=F, italic=True, color="595959"); blue = Font(name=F, color="0000FF")
hdr_fill = PatternFill("solid", fgColor="1F3864"); hdr_font = Font(name=F, bold=True, color="FFFFFF"); yellow = PatternFill("solid", fgColor="FFFF00")

def header(ws, row, names, width=11):
    for j, h in enumerate(names, start=1):
        c = ws.cell(row=row, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = width

ind = pd.read_csv(f"{raw}/ind48_vw_daily.csv", parse_dates=["date"])
ff = pd.read_csv(f"{raw}/ff3_daily.csv", parse_dates=["date"])
h15 = pd.read_csv(f"{raw}/h15_daily.csv", parse_dates=["date"])
tg = pd.read_csv(f"{raw}/fed_target_changes.csv", parse_dates=["effective_date"])
d = ff.merge(ind, on="date"); d = d[d.date >= START].reset_index(drop=True)
h15 = h15[h15.date >= START].reset_index(drop=True)
inds = [c for c in ind.columns if c != "date"]
td = pd.DatetimeIndex(d.date)

# Announcement dates. Until 2008 the Board's table lists the announcement day. From December 2015 it lists the day
# the new range took effect, the business day after the announcement; the cut of Sunday 15 March 2020 is first
# traded on Monday 16 March. Intermeeting (unscheduled) moves are taken from the FOMC's press releases.
UNSCHEDULED = {"1994-04-18", "1998-10-15", "2001-01-03", "2001-04-18", "2001-09-17", "2008-01-22", "2008-10-08", "2020-03-03", "2020-03-16"}
tg = tg[(tg.effective_date >= "1994-01-01") & (tg.effective_date <= d.date.max())].reset_index(drop=True)
def announcement(e):
    if e == pd.Timestamp("2020-03-16"): return e
    return td[td < e][-1] if e >= pd.Timestamp("2009-01-01") else e
tg["announce"] = tg.effective_date.map(announcement)
tg["type"] = np.where(tg.announce.dt.strftime("%Y-%m-%d").isin(UNSCHEDULED), "unscheduled", "scheduled")
assert tg.announce.isin(td).all() and tg.announce.isin(h15.date).all() and (tg.type == "unscheduled").sum() == 9

wb = Workbook(); ws0 = wb.active; ws0.title = "README"

# Daily sheet: header row 3, data from row 4
wd = wb.create_sheet("Daily")
wd["A1"] = f"REAL DATA. Daily returns in percent, {d.date.min():%d %B %Y} to {d.date.max():%d %B %Y}. Fama-French factors and 48 value-weighted industry portfolios (French library, CRSP vintage October 2026)."; wd["A1"].font = grey
cols = ["date", "Mkt-RF", "RF", "Mkt", "SMB", "HML"] + inds
header(wd, 3, cols, 8); wd.column_dimensions["A"].width = 11
for i, row in enumerate(d[["date", "Mkt-RF", "RF"]].itertuples(index=False), start=4):
    wd.cell(row=i, column=1, value=row.date.to_pydatetime()).number_format = "yyyy-mm-dd"
    wd.cell(row=i, column=2, value=float(row[1])); wd.cell(row=i, column=3, value=float(row[2]))
    wd.cell(row=i, column=4, value=f"=B{i}+C{i}")
vals = d[["SMB", "HML"] + inds].to_numpy()
for i in range(len(d)):
    for j in range(vals.shape[1]):
        wd.cell(row=i + 4, column=5 + j, value=float(vals[i, j]))
wd.freeze_panes = "B4"
last = len(d) + 3

# H15 sheet
wh = wb.create_sheet("H15")
wh["A1"] = "REAL DATA. Federal Reserve statistical release H.15, daily, percent per year: 3-month Treasury bill (secondary market), 2-year and 10-year Treasury constant maturity."; wh["A1"].font = grey
header(wh, 3, ["date", "tbill_3m", "cmt_2y", "cmt_10y"], 11)
for i, row in enumerate(h15.itertuples(index=False), start=4):
    wh.cell(row=i, column=1, value=row.date.to_pydatetime()).number_format = "yyyy-mm-dd"
    for j, v in enumerate(row[1:], start=2):
        wh.cell(row=i, column=j, value=float(v))
wh.freeze_panes = "A4"

# Events sheet
we = wb.create_sheet("Events")
we["A1"] = "FOMC changes in the target federal funds rate, February 1994 to September 2026"; we["A1"].font = title
we["A2"] = "Columns A to E are data (Federal Reserve Board, 'Open Market Operations'); F to J are formulas that look up rates and returns on the announcement day."; we["A2"].font = grey
header(we, 4, ["effective date", "announcement day (event day 0)", "change (bp)", "new level (%)", "type", "direction",
               "change in 3m T-bill on day 0 (bp)", "change in 2y yield on day 0 (bp)", "market return day 0 (%)", "Banks return day 0 (%)"], 14)
we.row_dimensions[4].height = 45
bank_col = get_column_letter(cols.index("Banks") + 1)
for i, e in enumerate(tg.itertuples(index=False), start=5):
    we.cell(row=i, column=1, value=e.effective_date.to_pydatetime()).number_format = "yyyy-mm-dd"
    we.cell(row=i, column=2, value=e.announce.to_pydatetime()).number_format = "yyyy-mm-dd"
    we.cell(row=i, column=3, value=int(e.change_bp)); we.cell(row=i, column=4, value=str(e.level)); we.cell(row=i, column=5, value=e.type)
    we.cell(row=i, column=6, value=f'=IF(C{i}>0,"hike","cut")')
    we.cell(row=i, column=7, value=f"=100*(INDEX(H15!$B:$B,MATCH(B{i},H15!$A:$A,0))-INDEX(H15!$B:$B,MATCH(B{i},H15!$A:$A,0)-1))").number_format = "0"
    we.cell(row=i, column=8, value=f"=100*(INDEX(H15!$C:$C,MATCH(B{i},H15!$A:$A,0))-INDEX(H15!$C:$C,MATCH(B{i},H15!$A:$A,0)-1))").number_format = "0"
    we.cell(row=i, column=9, value=f"=INDEX(Daily!$D:$D,MATCH(B{i},Daily!$A:$A,0))").number_format = "0.00"
    we.cell(row=i, column=10, value=f"=INDEX(Daily!${bank_col}:${bank_col},MATCH(B{i},Daily!$A:$A,0))").number_format = "0.00"
ne = len(tg) + 4
r = ne + 2
we.cell(row=r, column=1, value="Summary").font = bold
summ = [("Number of events", f"=COUNT(C5:C{ne})", "0"),
        ("Unscheduled moves", f'=COUNTIF(E5:E{ne},"unscheduled")', "0"),
        ("Mean market return on day 0, all events (%)", f"=AVERAGE(I5:I{ne})", "0.00"),
        ("Mean market return on day 0, unscheduled cuts (%)", f'=AVERAGEIFS(I5:I{ne},E5:E{ne},"unscheduled",F5:F{ne},"cut")', "0.00"),
        ("Slope of market return on T-bill change (% per bp)", f"=SLOPE(I5:I{ne},G5:G{ne})", "0.000"),
        ("Correlation of market return and T-bill change", f"=CORREL(I5:I{ne},G5:G{ne})", "0.00")]
for k, (lab, f, fmt) in enumerate(summ, start=r + 1):
    we.cell(row=k, column=1, value=lab); c = we.cell(row=k, column=7, value=f); c.number_format = fmt
we.column_dimensions["A"].width = 14; we.freeze_panes = "A5"

# Event_Lab sheet
wl = wb.create_sheet("Event_Lab", 1)
wl["A1"] = "A one-event study with the market model"; wl["A1"].font = title
wl["A2"] = "Yellow cells (blue text) are inputs: choose any event day in Daily and any of the 48 industries. Everything else is a formula."; wl["A2"].font = grey
inputs = [(4, "Event day 0 (a trading day)", pd.Timestamp("2001-01-03").to_pydatetime(), "yyyy-mm-dd"),
          (5, "Industry (header of Daily)", "Banks", "@"),
          (6, "Estimation window start (days relative to 0)", -250, "0"),
          (7, "Estimation window end (days relative to 0)", -31, "0")]
for rr, lab, v, fmt in inputs:
    wl.cell(row=rr, column=1, value=lab).font = norm
    c = wl.cell(row=rr, column=2, value=v); c.font = blue; c.fill = yellow; c.number_format = fmt
dv = DataValidation(type="list", formula1=f"=Daily!$G$3:${get_column_letter(len(cols))}$3", allow_blank=False); wl.add_data_validation(dv); dv.add("B5")
calc = [(9, "Row of day 0 in Daily", "=MATCH(B4,Daily!$A:$A,0)", "0"),
        (10, "Column of the industry in Daily", "=MATCH(B5,Daily!$3:$3,0)", "0"),
        (11, "Estimation window length T (days)", "=B7-B6+1", "0"),
        (12, "alpha (% per day)", "=INTERCEPT(OFFSET(Daily!$A$1,B9-1+B6,B10-1,B11,1),OFFSET(Daily!$D$1,B9-1+B6,0,B11,1))", "0.0000"),
        (13, "beta", "=SLOPE(OFFSET(Daily!$A$1,B9-1+B6,B10-1,B11,1),OFFSET(Daily!$D$1,B9-1+B6,0,B11,1))", "0.000"),
        (14, "s: residual standard deviation (%)", "=STEYX(OFFSET(Daily!$A$1,B9-1+B6,B10-1,B11,1),OFFSET(Daily!$D$1,B9-1+B6,0,B11,1))", "0.000"),
        (15, "Mean market return in estimation window (%)", "=AVERAGE(OFFSET(Daily!$D$1,B9-1+B6,0,B11,1))", "0.0000"),
        (16, "Sum of squared deviations of the market return", "=DEVSQ(OFFSET(Daily!$D$1,B9-1+B6,0,B11,1))", "0.00")]
for rr, lab, f, fmt in calc:
    wl.cell(row=rr, column=1, value=lab); c = wl.cell(row=rr, column=2, value=f); c.number_format = fmt
wl["D4"] = "Results"; wl["D4"].font = bold
res = [(5, "AR on day 0 (%)", "=F31", "0.00"),
       (6, "t statistic of AR(0), s only", "=F31/B14", "0.00"),
       (7, "t statistic of AR(0), with prediction error (Patell)", "=F31/(B14*SQRT(1+1/B11+(D31-B15)^2/B16))", "0.00"),
       (8, "CAR(-1,+1) (%)", "=SUM(F30:F32)", "0.00"),
       (9, "t statistic of CAR(-1,+1)", "=E8/(B14*SQRT(3))", "0.00"),
       (10, "CAR(-10,+10) (%)", "=G41", "0.00"),
       (11, "t statistic of CAR(-10,+10)", "=E10/(B14*SQRT(21))", "0.00")]
for rr, lab, f, fmt in res:
    wl.cell(row=rr, column=4, value=lab); c = wl.cell(row=rr, column=5, value=f); c.number_format = fmt
heads = ["tau", "date", "industry return (%)", "market return (%)", "normal return (%)", "AR (%)", "CAR from -10 (%)", "AR / s", "upper band (%)", "lower band (%)"]
for j, h in enumerate(heads, start=1):
    c = wl.cell(row=20, column=j, value=h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
wl.row_dimensions[20].height = 32
for k, tau in enumerate(range(-10, 11)):
    i = 21 + k
    wl.cell(row=i, column=1, value=tau)
    wl.cell(row=i, column=2, value=f"=INDEX(Daily!$A:$A,$B$9+A{i})").number_format = "yyyy-mm-dd"
    wl.cell(row=i, column=3, value=f"=INDEX(Daily!$A:${get_column_letter(len(cols))},$B$9+A{i},$B$10)").number_format = "0.00"
    wl.cell(row=i, column=4, value=f"=INDEX(Daily!$D:$D,$B$9+A{i})").number_format = "0.00"
    wl.cell(row=i, column=5, value=f"=$B$12+$B$13*D{i}").number_format = "0.00"
    wl.cell(row=i, column=6, value=f"=C{i}-E{i}").number_format = "0.00"
    wl.cell(row=i, column=7, value=f"=SUM(F$21:F{i})").number_format = "0.00"
    wl.cell(row=i, column=8, value=f"=F{i}/$B$14").number_format = "0.00"
    wl.cell(row=i, column=9, value=f"=1.96*$B$14*SQRT(A{i}+11)").number_format = "0.00"
    wl.cell(row=i, column=10, value=f"=-I{i}").number_format = "0.00"
wl.column_dimensions["A"].width = 44; wl.column_dimensions["B"].width = 12; wl.column_dimensions["D"].width = 46
for c in "CEFGHIJ":
    wl.column_dimensions[c].width = 12
ch = LineChart(); ch.title = "CAR with 95% band under the null"; ch.y_axis.title = "%"; ch.x_axis.title = "event day"
ch.add_data(Reference(wl, min_col=7, min_row=20, max_row=41), titles_from_data=True)
ch.add_data(Reference(wl, min_col=9, min_row=20, max_row=41), titles_from_data=True)
ch.add_data(Reference(wl, min_col=10, min_row=20, max_row=41), titles_from_data=True)
ch.set_categories(Reference(wl, min_col=1, min_row=21, max_row=41))
ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False; ch.height = 7.5; ch.width = 16
wl.add_chart(ch, "L4")

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
lines = [("Week 6 dataset: event studies", title),
 ("Empirical Methods in Finance I. Mathis Mourey, The Hague University of Applied Sciences (THUAS) and Universite Grenoble Alpes.", norm), ("", norm),
 ("Sheets", bold),
 ("Event_Lab: a one-event study with the market model (estimation window, abnormal returns, CAR, t statistics, chart). Change the yellow cells.", norm),
 (f"Events: the {len(tg)} changes in the FOMC's target federal funds rate from February 1994 to September 2026, with formulas that look up rate changes and returns on the announcement day.", norm),
 (f"Daily: {len(d):,} trading days, January 1990 to October 2026. Fama-French daily factors (Mkt-RF, SMB, HML, RF; Mkt = Mkt-RF + RF) and 48 value-weighted industry portfolios. Source: Kenneth R. French Data Library, CRSP vintage October 2026, downloaded 18 December 2026.", norm),
 ("H15: daily 3-month Treasury bill rate (secondary market) and 2-year and 10-year constant-maturity Treasury yields. Source: Board of Governors of the Federal Reserve System, statistical release H.15, Data Download Program, downloaded 18 December 2026.", norm),
 ("", norm), ("Event dates", bold),
 ("Target changes are from the Board's 'Open Market Operations' page and its archive. Until 2008 the Board lists the announcement day. From December 2015 it lists the day the new range took effect, the business day after the announcement; we use that previous trading day. The cut announced on Sunday 15 March 2020 is first traded on Monday 16 March.", norm),
 ("Unscheduled (intermeeting) moves, from the FOMC's press releases: 18 April 1994, 15 October 1998, 3 January 2001, 18 April 2001, 17 September 2001, 22 January 2008, 8 October 2008, 3 March 2020 and 15 (traded 16) March 2020.", norm),
 ("", norm), ("Units", bold),
 ("Returns are in percent per day (1.2 means 1.2%). Rates are in percent per year; changes in the Events sheet are in basis points (1 bp = 0.01 percentage point).", norm),
 ("", norm), ("SHA-256 of source files", bold)]
for fn in ["48_Industry_Portfolios_Daily.csv", "F-F_Research_Data_Factors_daily.csv", "h15.zip", "fed_openmarket.htm", "fed_openmarket_archive.htm"]:
    lines.append((f"{fn}: {sha(f'{raw}/{fn}')}", Font(name="Courier New", size=9)))
for i, (t, fnt) in enumerate(lines, start=1):
    ws0.cell(row=i, column=1, value=t).font = fnt
ws0.column_dimensions["A"].width = 170
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if c.font is None or c.font.name != F and c.font.name != "Courier New":
                c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, color=c.font.color, size=c.font.size)
wb.save(out); print("saved", out, "events", len(tg), "days", len(d))
