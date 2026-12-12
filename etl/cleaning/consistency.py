"""Step 3: make the rows satisfy the dependencies that the database will enforce."""

from pathlib import Path

import pandas as pd

FIRST_YEAR, LAST_YEAR = 1990, 2024  # [C4] 2025 is incomplete
SHORT_NAMES = Path(__file__).with_name("short_names.csv")


def complete_countries(iso):
    """[C1] The ISO list lacks Kosovo, and Taiwan has no region."""
    iso = iso.copy()
    taiwan = iso["iso3"] == "TWN"
    iso.loc[taiwan, ["name", "region", "continent"]] = ["Taiwan", "Eastern Asia", "Asia"]
    iso.loc[len(iso)] = ["XKX", "Kosovo", "Southern Europe", "Europe"]
    return iso


def keep_known_countries(table, codes):
    """[C3] Inclusion dependency: every iso3 must exist in Country.

    Deletion-based repair: a group such as "Arab World" is not a country, so there is
    nothing to correct. Returns the kept rows and the codes that were removed.
    """
    known = table["iso3"].isin(codes)
    return table[known], sorted(set(table.loc[~known, "iso3"]))


def keep_years(table):
    return table[table["year"].between(FIRST_YEAR, LAST_YEAR)]


def require_unique(table, key):
    """[C6] Functional dependency: the key must determine the row."""
    repeated = table[table.duplicated(key, keep=False)]
    if len(repeated):
        raise ValueError(f"{key} appears more than once:\n{repeated.head()}")


def compare_sources(ours, other, limit):
    """Do two sources agree on the same field? Returns (shared pairs, pairs further apart)."""
    both = ours.merge(other, on=["iso3", "year"], suffixes=("", "_other"))
    return len(both), int(((both["value"] - both["value_other"]).abs() > limit).sum())


def region_table(countries):
    """region -> continent holds, so continent belongs in its own table."""
    regions = countries[["region", "continent"]].drop_duplicates().sort_values("region")
    require_unique(regions, ["region"])
    regions = regions.rename(columns={"region": "name"})
    regions.insert(0, "region_id", range(1, len(regions) + 1))
    return regions


def short_names(countries):
    """[C7] Show the everyday name, such as "Venezuela" for "Venezuela, Bolivarian Republic of".

    The ISO names are only used to match the sources; the code stays the key. The list is
    written by hand, and the run stops if it names a code we do not have or makes two names equal.
    """
    chosen = pd.read_csv(SHORT_NAMES, keep_default_na=False).set_index("iso3")["name"]
    unknown = sorted(set(chosen.index) - set(countries["iso3"]))
    if unknown:
        raise ValueError(f"short_names.csv names codes that are not countries: {unknown}")
    renamed = countries.assign(name=countries["iso3"].map(chosen).fillna(countries["name"]))
    require_unique(renamed, ["name"])
    return renamed


def country_table(countries, regions):
    region_ids = dict(zip(regions["name"], regions["region_id"]))
    countries = short_names(countries)
    return pd.DataFrame(
        {
            "iso3": countries["iso3"],
            "name": countries["name"],
            "region_id": countries["region"].map(region_ids),
        }
    ).sort_values("iso3")
