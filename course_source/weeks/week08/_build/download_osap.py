"""Downloads the original-paper portfolio returns of Chen and Zimmermann (Open Source Asset Pricing, release 2026.10)
and keeps the long-short rows. Usage: python download_osap.py RAW_DIR. Requires: pip install openassetpricing."""
import sys, os
import openassetpricing as oap
raw = sys.argv[1]
o = oap.OpenAP(202610)
df = o.dl_port("op", "pandas")
df[df.port == "LS"].to_csv(os.path.join(raw, "osap_ls.csv"), index=False)
print(df.shape)
