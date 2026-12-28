"""Extracts the daily market excess return and T-bill return from the French library file.
Usage: python prep_ff_daily.py F-F_Research_Data_Factors_daily.csv ff_daily.csv"""
import sys
import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
rows = []
for line in open(src):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) == 5 and parts[0].isdigit() and len(parts[0]) == 8:
        rows.append((pd.to_datetime(parts[0], format="%Y%m%d"), float(parts[1]), float(parts[4])))
d = pd.DataFrame(rows, columns=["date", "Mkt-RF", "RF"])
d.to_csv(dst, index=False, date_format="%Y-%m-%d")
print(len(d), d.date.min().date(), d.date.max().date())
