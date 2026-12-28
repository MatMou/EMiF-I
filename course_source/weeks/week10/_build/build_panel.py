"""Builds the firm-year panel of Week 10 from SEC XBRL frames and SEC submission files (SIC codes).
Usage: python build_panel.py RAW_DIR OUT.csv
Balance-sheet items: calendar-year-end instants (CY{year}Q4I). Flows: calendar-year durations (CY{year}).
Interest expense: us-gaap InterestExpense. Depreciation and amortisation: DepreciationDepletionAndAmortization,
else DepreciationAndAmortization. Public float: dei EntityPublicFloat at the end of the second quarter."""
import json, sys
import pandas as pd
from pathlib import Path

raw = Path(sys.argv[1]); out = sys.argv[2]
rows = []
for f in sorted((raw / "frames").glob("*.json")):
    tag, frame = f.stem.split("_CY")
    for r in json.loads(f.read_text())["data"]:
        rows.append((r["cik"], r["entityName"], int(frame[:4]), tag, r["val"]))
x = pd.DataFrame(rows, columns=["cik", "name", "fy", "tag", "val"])
p = x.pivot_table(index=["cik", "fy"], columns="tag", values="val", aggfunc="first").reset_index()
p["name"] = p["cik"].map(x.sort_values("fy").groupby("cik")["name"].last())
subs = pd.concat([pd.read_csv(f, sep="\t", dtype=str, usecols=["cik", "sic", "filed"]) for f in sorted(raw.glob("sub_*.txt"))])
subs = subs.dropna(subset=["sic"]).sort_values("filed")
sic = subs.groupby("cik")["sic"].last().astype(int); sic.index = sic.index.astype(int)
p["sic"] = p["cik"].map(sic)
p["liabilities"] = p["Liabilities"].fillna(p["LiabilitiesAndStockholdersEquity"] - p["StockholdersEquity"])
p["da"] = p["DepreciationDepletionAndAmortization"].fillna(p["DepreciationAndAmortization"])
p = p.rename(columns={"Assets": "assets", "StockholdersEquity": "equity", "PropertyPlantAndEquipmentNet": "ppe", "OperatingIncomeLoss": "op_income",
                      "NetIncomeLoss": "net_income", "EntityPublicFloat": "public_float", "InterestExpense": "interest"})
keep = ["cik", "name", "sic", "fy", "assets", "liabilities", "equity", "ppe", "op_income", "net_income", "interest", "da", "public_float"]
p = p[keep]
for c in keep[4:]:
    p[c] = p[c] / 1e6
p = p.dropna(subset=["assets"]).sort_values(["cik", "fy"])
p.to_csv(out, index=False)
print(p.shape, p.cik.nunique(), "firms"); print(p.groupby("fy")[["interest", "da", "op_income"]].count().T.to_string())
