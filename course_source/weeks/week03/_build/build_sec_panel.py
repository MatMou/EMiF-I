import json, glob, sys
import numpy as np, pandas as pd
from pathlib import Path
raw = Path(sys.argv[1]); out = sys.argv[2]
rows = []
for f in sorted((raw / "frames").glob("*.json")):
    tag, frame = f.stem.split("_CY")
    year = int(frame[:4])
    d = json.loads(f.read_text())
    for r in d["data"]:
        rows.append((r["cik"], r["entityName"], year, tag, r["val"], r["end"]))
x = pd.DataFrame(rows, columns=["cik", "name", "fy", "tag", "val", "end"])
p = x.pivot_table(index=["cik", "fy"], columns="tag", values="val", aggfunc="first").reset_index()
names = x.sort_values("fy").groupby("cik")["name"].last()
p["name"] = p["cik"].map(names)
# SIC from submission files (latest available)
subs = []
for f in sorted(raw.glob("sub_*.txt")):
    s = pd.read_csv(f, sep="\t", dtype=str, usecols=["cik", "sic", "filed"])
    subs.append(s)
s = pd.concat(subs).dropna(subset=["sic"]).sort_values("filed")
sic = s.groupby("cik")["sic"].last().astype(int); sic.index = sic.index.astype(int)
p["sic"] = p["cik"].map(sic)
eq = p["StockholdersEquity"]
liab = p["Liabilities"].fillna(p["LiabilitiesAndStockholdersEquity"] - eq)
p["liabilities"] = liab
keep = ["cik", "name", "sic", "fy", "Assets", "liabilities", "StockholdersEquity", "PropertyPlantAndEquipmentNet", "OperatingIncomeLoss", "NetIncomeLoss"]
p = p[keep].rename(columns={"Assets": "assets", "StockholdersEquity": "equity", "PropertyPlantAndEquipmentNet": "ppe",
                            "OperatingIncomeLoss": "op_income", "NetIncomeLoss": "net_income"})
for c in ["assets", "liabilities", "equity", "ppe", "op_income", "net_income"]:
    p[c] = p[c] / 1e6        # $ million
p.to_csv(out, index=False)
print(p.shape, p.cik.nunique(), "firms"); print(p.notna().mean().round(2))
print(p.groupby("fy").size().to_dict())
