import sys, glob
import pandas as pd, numpy as np
raw, out = sys.argv[1], sys.argv[2]
frames = []
for f in sorted(glob.glob(f"{raw}/sub_2024q*.txt")):
    d = pd.read_csv(f, sep="\t", dtype=str, usecols=["adsh", "cik", "name", "sic", "countryinc", "afs", "fye", "form", "period", "fy", "fp", "filed"])
    d["quarter_file"] = f.split("_")[-1][:6]
    frames.append(d)
s = pd.concat(frames)
k = s[s["form"] == "10-K"].copy()
k["period"] = pd.to_datetime(k["period"], format="%Y%m%d"); k["filed"] = pd.to_datetime(k["filed"], format="%Y%m%d")
k["lag_days"] = (k["filed"] - k["period"]).dt.days
k = k.sort_values("filed").drop_duplicates("cik", keep="first")
k = k[(k.lag_days > 0) & (k.lag_days < 400)]
k["fye_month"] = k["period"].dt.month
k["filer_status"] = k["afs"].fillna("missing")
cols = ["cik", "name", "sic", "countryinc", "filer_status", "period", "filed", "lag_days", "fye_month", "fy", "adsh"]
k[cols].to_csv(f"{out}/sec_10k_2024.csv", index=False)
print(len(k), "10-K filings")
print(k.lag_days.describe(percentiles=[.1,.25,.5,.75,.9,.95,.99]).round(1))
print(k.groupby("filer_status").lag_days.describe(percentiles=[.5,.9]).round(1))
print("share Dec FYE", round((k.fye_month==12).mean(),3)); print(k.fye_month.value_counts().sort_index())
for d in (90, 120, 150, 182):
    print(d, "share filed later than", round((k.lag_days > d).mean(), 4))
print(k.period.min(), k.period.max())
