"""Downloads the SEC XBRL frames used in Week 10. Usage: python get_frames_w10.py RAW_DIR
The SEC asks automated clients to identify themselves: replace the User-Agent with your own name and e-mail address.
SIC codes come from the SEC financial statement data sets (https://www.sec.gov/dera/data/financial-statement-data-sets),
files sub.txt of 2012q1, 2016q1, 2020q1 and 2024q1-q4, saved as sub_YYYYqN.txt in RAW_DIR."""
import time, urllib.request, sys
from pathlib import Path
UA = "Your Name your.email@example.org"
out = Path(sys.argv[1]) / "frames"; out.mkdir(parents=True, exist_ok=True)
specs = [("us-gaap", "Assets", "Q4I"), ("us-gaap", "StockholdersEquity", "Q4I"), ("us-gaap", "LiabilitiesAndStockholdersEquity", "Q4I"),
         ("us-gaap", "Liabilities", "Q4I"), ("us-gaap", "PropertyPlantAndEquipmentNet", "Q4I"), ("us-gaap", "OperatingIncomeLoss", ""),
         ("us-gaap", "NetIncomeLoss", ""), ("dei", "EntityPublicFloat", "Q2I"),
         ("us-gaap", "InterestExpense", ""), ("us-gaap", "DepreciationDepletionAndAmortization", ""), ("us-gaap", "DepreciationAndAmortization", "")]
for year in range(2010, 2025):
    for tax, tag, per in specs:
        f = out / f"{tag}_CY{year}{per}.json"
        if f.exists():
            continue
        url = f"https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/USD/CY{year}{per}.json"
        for attempt in range(3):
            try:
                f.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()); break
            except Exception as e:
                print("retry", url, e); time.sleep(2)
        time.sleep(0.15)
print("done", len(list(out.glob("*.json"))))
