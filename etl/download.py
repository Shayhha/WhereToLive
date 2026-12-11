"""Download every raw dataset into data/raw/, one folder per source.

    python etl/download.py            download what is missing
    python etl/download.py --force    download everything again

Needs only the Python standard library and no Kaggle account.
Each run updates data/raw/manifest.json with the date, size and SHA-256 of every file.
"""

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/"
WORLD_BANK = "https://api.worldbank.org/v2/en/indicator/{}?downloadformat=csv"
# Monthly temperature (tas) and rain (pr) averaged over each country, from the CRU TS 4.10 data.
CLIMATE = (
    "https://cckpapi.worldbank.org/cckp/v1/"
    "cru-x0.5_timeseries_tas,pr_timeseries_monthly_1901-2025_mean_historical_cru_ts4.10_mean/"
    "all_countries?_format=json"
)
WHO_OFFICIAL = "https://ghoapi.azureedge.net/api/"
ISO_LIST = (
    "https://raw.githubusercontent.com/lukes/"
    "ISO-3166-Countries-with-Regional-Codes/master/all/all.csv"
)
# Every place in the world with 500 people or more, and the names of states and provinces.
GEONAMES = "https://download.geonames.org/export/dump/"

# folder -> (Kaggle dataset, files we expect inside the zip)
KAGGLE_DATASETS = {
    "happiness_history": (
        "jainaru/world-happiness-report-2024-yearly-updated",
        ["World-happiness-report-updated_2024.csv", "World-happiness-report-2024.csv"],
    ),
    "happiness_yearly": (
        "unsdsn/world-happiness",
        ["2015.csv", "2016.csv", "2017.csv", "2018.csv", "2019.csv"],
    ),
    "who_kaggle": ("kumarajarshi/life-expectancy-who", ["Life Expectancy Data.csv"]),
    "city_prices": ("mvieira101/global-cost-of-living", ["cost-of-living_v2.csv"]),
}

WORLD_BANK_INDICATORS = {
    "NY.GDP.PCAP.PP.KD": "GDP per person",
    "SL.UEM.TOTL.ZS": "Unemployment",
    "FP.CPI.TOTL.ZG": "Inflation",
    "SP.DYN.LE00.IN": "Life expectancy",
    "SP.DYN.IMRT.IN": "Infant mortality",
    "SH.MED.PHYS.ZS": "Physicians",
    "SE.SEC.ENRR": "Secondary enrolment",
    "VC.IHR.PSRC.P5": "Homicides",
    "IT.NET.USER.ZS": "Internet users",
    "EN.ATM.PM25.MC.M3": "Air pollution (PM2.5)",
    "SP.POP.TOTL": "Population",
}

# Answer key for checking our repairs. Never loaded into the database.
WHO_INDICATORS = {
    "WHOSIS_000004": "Adult mortality",
    "WHOSIS_000001": "Life expectancy",
}


def fetch(url: str, attempts: int = 3) -> bytes:
    """Return the body of a URL, retrying on network errors."""
    # Kaggle answers 404 when a script claims to be a browser, so we use an honest name.
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-downloader/1.0"})
    attempt = 1
    while True:
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read()
        except OSError:
            if attempt >= attempts:
                raise
            time.sleep(2 * attempt)
            attempt += 1


def kaggle_files(dataset, expected):
    with zipfile.ZipFile(io.BytesIO(fetch(KAGGLE + dataset))) as archive:
        return {name: archive.read(name) for name in expected}


def world_bank_file(code):
    """The zip also holds metadata files, and its file names change between releases."""
    with zipfile.ZipFile(io.BytesIO(fetch(WORLD_BANK.format(code)))) as archive:
        [name] = [n for n in archive.namelist() if n.startswith("API_")]
        return {f"{code}.csv": archive.read(name)}


def who_file(code):
    body = fetch(WHO_OFFICIAL + code)
    if not json.loads(body).get("value"):
        raise ValueError("the WHO API returned no rows")
    return {f"{code}.json": body}


def climate_file():
    body = fetch(CLIMATE)
    data = json.loads(body).get("data") or {}
    if not data.get("tas") or not data.get("pr"):
        raise ValueError("the climate API returned no temperature or rain")
    return {"monthly.json": body}


def geonames_files():
    """The reference list of places, for the cities. The places file comes as a zip."""
    with zipfile.ZipFile(io.BytesIO(fetch(GEONAMES + "cities500.zip"))) as archive:
        places = archive.read("cities500.txt")
    return {"cities500.txt": places, "admin1CodesASCII.txt": fetch(GEONAMES + "admin1CodesASCII.txt")}


def build_jobs():
    """List of (label, folder, expected file names, function returning {name: bytes})."""
    jobs = [
        ("ISO country list", "iso", ["countries.csv"], lambda: {"countries.csv": fetch(ISO_LIST)}),
        ("GeoNames places", "geonames", ["cities500.txt", "admin1CodesASCII.txt"], geonames_files),
    ]
    for folder, (dataset, files) in KAGGLE_DATASETS.items():
        jobs.append((dataset, folder, files, lambda d=dataset, f=files: kaggle_files(d, f)))
    for code, label in WORLD_BANK_INDICATORS.items():
        jobs.append((label, "worldbank", [f"{code}.csv"], lambda c=code: world_bank_file(c)))
    jobs.append(("Monthly temperature and rain", "climate", ["monthly.json"], climate_file))
    for code, label in WHO_INDICATORS.items():
        jobs.append(
            (f"{label} (official WHO)", "who_official", [f"{code}.json"], lambda c=code: who_file(c))
        )
    return jobs


def main():
    parser = argparse.ArgumentParser(description="Download the raw datasets.")
    parser.add_argument("--force", action="store_true", help="download files that already exist")
    parser.add_argument("--out", type=Path, default=RAW_DIR, help="target folder")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    failed = []

    for label, folder, expected, download in build_jobs():
        target = args.out / folder
        if not args.force and all((target / name).exists() for name in expected):
            print(f"  have  {label}")
            continue
        try:
            files = download()
        except Exception as error:  # report it and carry on with the other datasets
            print(f"  FAIL  {label}: {error}")
            failed.append(label)
            continue
        target.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            (target / name).write_bytes(body)
            manifest[f"{folder}/{name}"] = {
                "downloaded": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), "utf-8")
        print(f"  ok    {label}")

    if failed:
        sys.exit(f"\n{len(failed)} dataset(s) failed: {', '.join(failed)}. Run the script again.")
    print(f"\nAll datasets are in {args.out}")


if __name__ == "__main__":
    main()
