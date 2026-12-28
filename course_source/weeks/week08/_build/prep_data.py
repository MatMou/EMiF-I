"""Builds the clean CSV files of Week 8.
Usage: python prep_data.py RAW_DIR
RAW_DIR holds the zipped French library files, q5_factors_monthly_2025.csv (Hou, Xue and Zhang, global-q.org),
osap_op_ports.csv (Chen and Zimmermann, Open Source Asset Pricing, release 2026.10, original-paper portfolios,
downloaded with the openassetpricing package) and SignalDoc.csv (their documentation of the 212 predictors)."""
import sys, os, zipfile
import numpy as np
import pandas as pd

raw = sys.argv[1]; out = os.path.join(raw, "clean"); os.makedirs(out, exist_ok=True)
for f in os.listdir(raw):
    if f.endswith(".zip"):
        zipfile.ZipFile(os.path.join(raw, f)).extractall(raw)

def section(fname, title):
    lines = open(os.path.join(raw, fname), encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(lines) if title in l)
    while not lines[i].startswith(","):
        i += 1
    cols = [c.strip() for c in lines[i].split(",")[1:]]
    rows = []
    for l in lines[i + 1:]:
        p = [x.strip() for x in l.split(",")]
        if not (p[0].isdigit() and len(p[0]) == 6):
            break
        rows.append([int(p[0])] + [float(x) for x in p[1:len(cols) + 1]])
    return pd.DataFrame(rows, columns=["yyyymm"] + cols).replace([-99.99, -999.0], np.nan)

ff5 = section("F-F_Research_Data_5_Factors_2x3.csv", "Mkt-RF,SMB,HML,RMW,CMA,RF")
mom = section("F-F_Momentum_Factor.csv", "Mom")
q5 = pd.read_csv(os.path.join(raw, "q5_factors_monthly_2025.csv")); q5["yyyymm"] = q5.year * 100 + q5.month
fac = ff5.merge(mom, on="yyyymm", how="left").merge(q5[["yyyymm", "R_ME", "R_IA", "R_ROE", "R_EG"]], on="yyyymm", how="left")
fac.to_csv(os.path.join(out, "factors.csv"), index=False)
for f, k in [("6_Portfolios_2x3.csv", "p6"), ("25_Portfolios_5x5.csv", "sbm25"), ("25_Portfolios_ME_OP_5x5.csv", "sop25"),
             ("25_Portfolios_ME_INV_5x5.csv", "sinv25"), ("25_Portfolios_ME_Prior_12_2.csv", "smom25")]:
    section(f, "Average Value Weighted Returns -- Monthly").to_csv(os.path.join(out, f"{k}.csv"), index=False)

src = "osap_ls.csv" if os.path.exists(os.path.join(raw, "osap_ls.csv")) else "osap_op_ports.csv"   # osap_ls.csv: the LS rows of osap_op_ports.csv
ls = pd.read_csv(os.path.join(raw, src), usecols=["signalname", "port", "date", "ret"])
ls = ls[ls.port == "LS"]; ls["yyyymm"] = pd.to_datetime(ls.date).dt.year * 100 + pd.to_datetime(ls.date).dt.month
wide = ls.pivot_table(index="yyyymm", columns="signalname", values="ret").sort_index()
wide.reset_index().to_csv(os.path.join(out, "predictors_ls.csv"), index=False)
doc = pd.read_csv(os.path.join(raw, "SignalDoc.csv"))
doc = doc[doc["Cat.Signal"] == "Predictor"][["Acronym", "Authors", "Year", "Journal", "SampleStartYear", "SampleEndYear", "T-Stat", "Return", "LongDescription", "Cat.Data"]]
doc = doc[doc.Acronym.isin(wide.columns)].sort_values("Acronym")
doc.to_csv(os.path.join(out, "predictor_doc.csv"), index=False)
print("factors", fac.shape, fac.yyyymm.min(), fac.yyyymm.max(), "| predictors", wide.shape, wide.index.min(), wide.index.max(), "| doc", doc.shape)
