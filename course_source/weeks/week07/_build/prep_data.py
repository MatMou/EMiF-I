"""Extracts the sections used in Week 7 from the French library files.
Usage: python prep_data.py RAW_DIR   (the zipped CSV files of the French library must be in RAW_DIR)."""
import sys, os, zipfile
import numpy as np
import pandas as pd

raw = sys.argv[1]
for f in os.listdir(raw):
    if f.endswith(".zip"):
        zipfile.ZipFile(os.path.join(raw, f)).extractall(raw)

def section(fname, title, monthly=True):
    """Reads the block that follows the first line containing `title` (a header line starting with a comma, then data rows)."""
    lines = open(os.path.join(raw, fname), encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(lines) if title in l)
    while not lines[i].startswith(","):
        i += 1
    cols = [c.strip() for c in lines[i].split(",")[1:]]
    rows = []
    for l in lines[i + 1:]:
        p = [x.strip() for x in l.split(",")]
        ok = p[0].isdigit() and len(p[0]) == (6 if monthly else 4)
        if not ok:
            break
        rows.append([int(p[0])] + [float(x) for x in p[1:len(cols) + 1]])
    df = pd.DataFrame(rows, columns=["yyyymm"] + cols).replace([-99.99, -999.0], np.nan)
    return df

out = {}
bm = "Portfolios_Formed_on_BE-ME.csv"
dec_cols = ["Lo 10", "2-Dec", "3-Dec", "4-Dec", "5-Dec", "6-Dec", "7-Dec", "8-Dec", "9-Dec", "Hi 10"]
for t, k in [("Value Weight Returns -- Monthly", "bm_vw"), ("Equal Weight Returns -- Monthly", "bm_ew"), ("Number of Firms in Portfolios", "bm_n"), ("Average Firm Size", "bm_size")]:
    df = section(bm, t); out[k] = df[["yyyymm"] + dec_cols].set_axis(["yyyymm"] + [f"D{i}" for i in range(1, 11)], axis=1)
mo = "10_Portfolios_Prior_12_2.csv"
for t, k in [("Value Weight Returns -- Monthly", "mom_vw"), ("Average Equal Weighted Returns -- Monthly", "mom_ew"), ("Number of Firms in Portfolios", "mom_n"), ("Average Firm Size", "mom_size")]:
    df = section(mo, t); out[k] = df.set_axis(["yyyymm"] + [f"D{i}" for i in range(1, 11)], axis=1)
for f, tag in [("25_Portfolios_5x5.csv", "sbm25"), ("100_Portfolios_10x10.csv", "sbm100")]:
    out[f"{tag}_ret"] = section(f, "Average Value Weighted Returns -- Monthly")
    out[f"{tag}_me"] = section(f, "Average Market Cap")
    out[f"{tag}_bm"] = section(f, "Value Weight Average of BE/ME Calculated")
    out[f"{tag}_n"] = section(f, "Number of Firms in Portfolios")
sm = "25_Portfolios_ME_Prior_12_2.csv"
out["smom25_ret"] = section(sm, "Average Value Weighted Returns -- Monthly")
out["smom25_me"] = section(sm, "Average Market Cap")
out["smom25_prior"] = section(sm, "Value-Weighted Average of Prior Returns")
out["smom25_n"] = section(sm, "Number of Firms in Portfolios")
ff = section("F-F_Research_Data_Factors.csv", "Mkt-RF,SMB,HML,RF".split(",")[0])
mom = section("F-F_Momentum_Factor.csv", "Mom")
out["factors"] = ff.merge(mom, on="yyyymm", how="left")
os.makedirs(os.path.join(raw, "clean"), exist_ok=True)
for k, df in out.items():
    df.to_csv(os.path.join(raw, "clean", f"{k}.csv"), index=False)
    print(f"{k:14s} {df.shape} {df.yyyymm.min()}-{df.yyyymm.max()} missing after 196307: {int(df[df.yyyymm >= 196307].isna().sum().sum())}")
