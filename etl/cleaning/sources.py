"""Step 1: read every raw file into rows with the same shape. Nothing is cleaned here.

Yearly values have the columns:  iso3 or country, year, field, value
"""

import csv
import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

HAPPINESS_FIELDS = {
    "Life Ladder": "happiness",
    "Social support": "social_support",
    "Freedom to make life choices": "freedom",
    "Perceptions of corruption": "corruption",
}

WORLD_BANK_FIELDS = {
    "SP.POP.TOTL": "population",
    "NY.GDP.PCAP.PP.KD": "gdp_per_person",
    "SL.UEM.TOTL.ZS": "unemployment",
    "FP.CPI.TOTL.ZG": "inflation",
    "SP.DYN.LE00.IN": "life_expectancy",
    "SP.DYN.IMRT.IN": "infant_mortality",
    "SH.MED.PHYS.ZS": "physicians",
    "EN.ATM.PM25.MC.M3": "air_pollution",
    "SE.SEC.ENRR": "secondary_enrolment",
    "VC.IHR.PSRC.P5": "homicide_rate",
    "IT.NET.USER.ZS": "internet_users",
}

CITY_FIELDS = {
    "x48": "rent_center",
    "x49": "rent_outside",
    "x54": "salary",
    "x1": "meal",
    "x28": "transport_ticket",
    "x36": "utilities",
    "x38": "internet",
}

# The columns of the GeoNames places file that we use. It has no header.
PLACE_COLUMNS = {
    0: "geonames_id",
    1: "name",
    2: "ascii_name",
    3: "other_names",  # separated by commas
    4: "latitude",
    5: "longitude",
    7: "feature",  # such as PPL, a town, or PPLX, a district of a bigger place
    8: "country",  # 2-letter code
    10: "state_code",
    14: "population",
}


def read_iso():
    """The reference list of countries: iso3, name, region, continent."""
    # [R1] keep_default_na=False, because Namibia's code "NA" would be read as a missing value.
    table = pd.read_csv(RAW_DIR / "iso" / "countries.csv", keep_default_na=False)
    table = table[["alpha-3", "name", "sub-region", "region"]]
    return table.set_axis(["iso3", "name", "region", "continent"], axis=1)


def read_alpha2():
    """iso3 -> the 2-letter code that GeoNames uses, such as USA -> US."""
    table = pd.read_csv(RAW_DIR / "iso" / "countries.csv", keep_default_na=False)  # [R1]
    return {**dict(zip(table["alpha-3"], table["alpha-2"])), "XKX": "XK"}  # [C1] Kosovo


def read_places():
    """GeoNames: every place with 500 people or more. Tab-separated, one place per line."""
    path = RAW_DIR / "geonames"
    table = pd.read_csv(
        path / "cities500.txt",
        sep="\t",
        header=None,
        usecols=list(PLACE_COLUMNS),
        names=list(PLACE_COLUMNS.values()),
        quoting=csv.QUOTE_NONE,  # names may contain quotes
        keep_default_na=False,  # [R1] Namibia is "NA" here too
        dtype=str,
    )
    table = table.astype({"geonames_id": int, "latitude": float, "longitude": float})
    table["population"] = pd.to_numeric(table["population"], errors="coerce").fillna(0).astype(int)
    states = pd.read_csv(
        path / "admin1CodesASCII.txt", sep="\t", header=None, usecols=[0, 1],
        names=["code", "state"], quoting=csv.QUOTE_NONE, keep_default_na=False, dtype=str,
    )
    codes = table["country"] + "." + table["state_code"]
    return table.assign(state=codes.map(dict(zip(states["code"], states["state"]))).fillna(""))


def read_happiness():
    path = RAW_DIR / "happiness_history" / "World-happiness-report-updated_2024.csv"
    table = pd.read_csv(path, encoding="latin-1")  # [R2] this file is not UTF-8
    table = table.rename(columns={"Country name": "country", **HAPPINESS_FIELDS})
    return _to_rows(table, ["country", "year"], HAPPINESS_FIELDS.values())


def read_extra_happiness_names():
    """[R4] Country names from the other happiness files. Their scores are 3-year averages, so unused."""
    names = set()
    files = [RAW_DIR / "happiness_history" / "World-happiness-report-2024.csv"]
    files += sorted((RAW_DIR / "happiness_yearly").glob("*.csv"))
    for path in files:
        table = pd.read_csv(path)
        # The column is called something else in almost every year.
        [column] = [c for c in table if c in ("Country", "Country name", "Country or region")]
        names |= set(table[column])
    return names


def read_who():
    """[R5] Only adult mortality is loaded. Life expectancy is compared with the World Bank."""
    table = pd.read_csv(RAW_DIR / "who_kaggle" / "Life Expectancy Data.csv")
    table.columns = table.columns.str.strip()  # "Life expectancy " has a trailing space
    table = table.rename(
        columns={
            "Country": "country",
            "Year": "year",
            "Adult Mortality": "adult_mortality",
            "Life expectancy": "life_expectancy",
        }
    )
    return _to_rows(table, ["country", "year"], ["adult_mortality", "life_expectancy"])


def read_world_bank():
    """[R3] Each file has one column per year. Turn the years into rows."""
    parts = []
    for code, field in WORLD_BANK_FIELDS.items():
        table = pd.read_csv(RAW_DIR / "worldbank" / f"{code}.csv", skiprows=4)
        years = [column for column in table if column.isdigit()]
        rows = table.melt(["Country Code"], years, "year", "value").dropna(subset="value")
        rows = rows.rename(columns={"Country Code": "iso3"})
        parts.append(rows.assign(year=rows["year"].astype(int), field=field))
    return pd.concat(parts, ignore_index=True)[["iso3", "year", "field", "value"]]


def read_climate():
    """[R3] The JSON is nested: variable -> country -> "1990-01" -> value."""
    body = json.loads((RAW_DIR / "climate" / "monthly.json").read_text("utf-8"))["data"]
    rows = [
        (iso3, int(month[:4]), int(month[5:]), value, body["pr"][iso3][month])
        for iso3, months in body["tas"].items()
        for month, value in months.items()
    ]
    return pd.DataFrame(rows, columns=["iso3", "year", "month", "temperature", "rainfall"])


def read_cities():
    path = RAW_DIR / "city_prices" / "cost-of-living_v2.csv"
    # [R1] The file writes a missing price as "nan".
    table = pd.read_csv(path, na_values=["nan"], keep_default_na=False)
    table = table.rename(columns={"city": "name", **CITY_FIELDS})
    table["enough_data"] = table["data_quality"] == 1
    return table[["name", "country", *CITY_FIELDS.values(), "enough_data"]]


def read_official_who(code):
    """The answer key for our repairs. Never loaded into the database."""
    path = RAW_DIR / "who_official" / f"{code}.json"
    table = pd.DataFrame(json.loads(path.read_text("utf-8"))["value"])
    table = table[(table["SpatialDimType"] == "COUNTRY") & (table["Dim1"] == "SEX_BTSX")]
    table = table[["SpatialDim", "TimeDim", "NumericValue"]]
    return table.set_axis(["iso3", "year", "official"], axis=1)


def _to_rows(table, keys, fields):
    """One column per field -> one row per value."""
    return table.melt(keys, list(fields), "field", "value").dropna(subset="value")
