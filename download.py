"""Step 1: all-cause deaths for 128 countries, and the official COVID-19 death counts, from two public repositories.

    ./venv/bin/python download.py   -> data/world_mortality.csv, data/jhu_deaths_global.csv, data/jhu_lookup.csv, results/pull.json

world_mortality.csv: the World Mortality Dataset (Karlinsky and Kobak), weekly or monthly all-cause deaths, 2015 to 2024, MIT licence.
  Cite: Karlinsky A, Kobak D. Tracking excess mortality across countries during the COVID-19 pandemic with the World Mortality Dataset. eLife 2021. https://doi.org/10.7554/eLife.69336
jhu_deaths_global.csv, jhu_lookup.csv: the Johns Hopkins CSSE COVID-19 data (cumulative confirmed deaths by country or province to 9 March 2023; the table of country codes and populations), CC BY 4.0.
  Cite: Dong E, Du H, Gardner L. An interactive web-based dashboard to track COVID-19 in real time. Lancet Inf Dis. 20(5):533-534. doi: 10.1016/S1473-3099(20)30120-1
The three files are 2.8 MB together and the first is updated by its authors, so the exact copies used are committed, with checksums.
"""
import hashlib
import json
import ssl
import urllib.request
from datetime import date
from pathlib import Path

import certifi

HERE = Path(__file__).parent
JHU = "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/"
FILES = {"world_mortality.csv": "https://raw.githubusercontent.com/akarlinsky/world_mortality/main/world_mortality.csv",
         "jhu_deaths_global.csv": JHU + "csse_covid_19_time_series/time_series_covid19_deaths_global.csv",
         "jhu_lookup.csv": JHU + "UID_ISO_FIPS_LookUp_Table.csv"}
CTX = ssl.create_default_context(cafile=certifi.where())


def main():
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "results").mkdir(exist_ok=True)
    info = {"pulled": date.today().isoformat(), "files": {}}
    for name, url in FILES.items():
        blob = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-portfolio (Rishit Raj Mathur)"}), context=CTX, timeout=180).read()
        (HERE / "data" / name).write_bytes(blob)
        info["files"][name] = {"url": url, "bytes": len(blob), "rows": blob.count(b"\n") - 1, "sha256": hashlib.sha256(blob).hexdigest()}
    (HERE / "results" / "pull.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps({k: (v["rows"], v["bytes"]) for k, v in info["files"].items()}))


if __name__ == "__main__":
    main()
