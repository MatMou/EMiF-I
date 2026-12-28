import json, time, urllib.request, sys
from pathlib import Path
UA = "Your Name your.email@example.org"
out = Path(sys.argv[1])
specs = [("Assets", "I"), ("StockholdersEquity", "I"), ("LiabilitiesAndStockholdersEquity", "I"), ("Liabilities", "I"),
         ("PropertyPlantAndEquipmentNet", "I"), ("OperatingIncomeLoss", ""), ("NetIncomeLoss", "")]
for year in range(2010, 2025):
    for tag, inst in specs:
        f = out / f"{tag}_CY{year}{'Q4I' if inst else ''}.json"
        if f.exists():
            continue
        url = f"https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/CY{year}{'Q4I' if inst else ''}.json"
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                f.write_bytes(urllib.request.urlopen(req, timeout=60).read()); break
            except Exception as e:
                print("retry", url, e); time.sleep(2)
        time.sleep(0.15)
print("done", len(list(out.glob("*.json"))))
