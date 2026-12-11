"""Clean the raw data and write one CSV per database table.

    python etl/clean.py        needs data/raw/, see download.py

Marks such as [E1] are rule IDs. docs/cleaning_rules.md explains every rule and why we chose it.

The order matters. Names come first, because everything else needs the country code. Errors
come before gaps, so that a wrong value is never used to fill another one.

Writes to data/clean/: region, country, country_year, climate and city (.csv), and
    name_matches.csv   every country name, its code and how it was matched
    city_matches.csv   every city, its GeoNames place and how it was found, for checking
    changes.csv        every value we repaired, filled or removed, with the original
    summary.json       the counts used in the report
"""

import hashlib
import json
from pathlib import Path

import pandas as pd

from cleaning import consistency, errors, impute, names, places, sources

CLEAN_DIR = Path(__file__).resolve().parent.parent / "data" / "clean"
CITY_FIELDS = list(sources.CITY_FIELDS.values())
YEAR_FIELDS = [
    *sources.HAPPINESS_FIELDS.values(),
    "population",
    "gdp_per_person",
    "unemployment",
    "inflation",
    "life_expectancy",
    "infant_mortality",
    "adult_mortality",
    "physicians",
    "air_pollution",
    "secondary_enrolment",
    "homicide_rate",
    "internet_users",
]
YEAR_KEY = ["iso3", "year", "field"]


def clean_yearly(happiness, who, world_bank):
    """Repair and fill the yearly values. Returns (values, changes)."""
    mortality = who[who["field"] == "adult_mortality"]
    values = pd.concat([happiness, mortality, world_bank], ignore_index=True)
    values = consistency.keep_years(values)
    consistency.require_unique(values, YEAR_KEY)

    wrong = errors.flag_yearly(values)  # [E6] emptied here, then filled if possible
    removed, good = values[wrong], values[~wrong]
    filled = impute.fill_years(good)

    changes = removed.merge(filled, on=YEAR_KEY, how="outer", suffixes=("_old", ""))
    changes = changes.rename(columns={"value_old": "original", "value": "new"})
    return pd.concat([good, filled], ignore_index=True), label_changes(changes, "CountryYear")


def clean_cities(cities, place_list, alpha2):
    """Match, repair and fill the cities. Returns (cities, matches, changes)."""
    cities = cities.assign(name=cities["name"].map(names.clean_city_name))
    cities = cities.sort_values(["iso3", "name"]).reset_index(drop=True)
    consistency.require_unique(cities, ["iso3", "name"])

    # Entity resolution: one GeoNames place per city, then one row per place
    matches = places.match_cities(cities, place_list, alpha2, places.read_decisions())
    moved = [
        {"table": "City", "iso3": new, "city": city, "field": "iso3", "action": "moved",
         "original": old, "new": new}
        for city, old, new in zip(matches["city"], matches["moved_from"], matches["iso3"]) if old
    ]  # [P7] a city that the source put in the wrong country
    cities = cities.assign(iso3=matches["iso3"]).join(matches[["geonames_id", "latitude", "longitude"]])
    cities = cities.sort_values(["iso3", "name"])
    consistency.require_unique(cities, ["iso3", "name"])
    cities, merged = places.merge_same_places(cities, CITY_FIELDS)
    consistency.require_unique(cities[cities["geonames_id"].notna()], ["geonames_id"])
    matches["merged_into"] = ""
    for row, kept in merged:
        matches.at[row.name, "merged_into"] = kept["name"]

    wrong = errors.flag_prices(cities, CITY_FIELDS)
    original = cities.copy()
    cities[CITY_FIELDS] = cities[CITY_FIELDS].mask(wrong)  # [E6]
    filled = impute.fill_rents(cities, CITY_FIELDS)

    flagged = [(city, field) for field in CITY_FIELDS for city in cities.index[wrong[field]]]
    rows = []
    for city, field in sorted({*flagged, *filled}):
        rows.append(
            {
                "iso3": cities.at[city, "iso3"],
                "city": cities.at[city, "name"],
                "field": field,
                "original": original.at[city, field],
                "new": filled.get((city, field)),
            }
        )
    for (city, field), value in filled.items():
        cities.at[city, field] = value

    cities = cities[cities[CITY_FIELDS].notna().any(axis=1)]  # [G8]
    merges = [
        {"table": "City", "iso3": row["iso3"], "city": row["name"], "field": "city",
         "action": "merged", "original": row["name"], "new": kept["name"]}
        for row, kept in merged
    ]  # [P5] the deleted row, and the row that was kept in its place
    changes = pd.concat([label_changes(pd.DataFrame(rows), "City"), pd.DataFrame(merges), pd.DataFrame(moved)])
    return cities, matches, changes


def label_changes(changes, table):
    """repaired: wrong, then filled. removed: wrong, left empty. filled: was missing."""
    action = pd.Series("repaired", index=changes.index)
    action[changes["original"].isna()] = "filled"
    action[changes["new"].isna()] = "removed"
    return changes.assign(table=table, action=action)


def fingerprint(tables):
    """A short code for the clean data. Equal codes mean that two computers got equal tables.

    Values are rounded to 6 digits, because the last digits may differ between processors.
    """
    digest = hashlib.sha256()
    for table in tables.values():
        text = table.to_csv(index=False, float_format="%.6g", lineterminator="\n")
        digest.update(text.encode("utf-8"))
    return digest.hexdigest()[:12]


def clean():
    """Run every step. Returns {file name: table} and the summary."""
    # 1. Read
    iso = sources.read_iso()
    happiness, who, cities = sources.read_happiness(), sources.read_who(), sources.read_cities()
    world_bank, climate = sources.read_world_bank(), sources.read_climate()
    climate["iso3"] = climate["iso3"].replace("KSV", "XKX")  # [C1] this source's code
    rows_read = {
        "happiness": happiness.groupby(["country", "year"]).ngroups,
        "who_adult_mortality": int((who["field"] == "adult_mortality").sum()),
        "cities": len(cities),
    }

    # 2. Names
    spellings = {*happiness["country"], *who["country"], *cities["country"]}
    spellings |= sources.read_extra_happiness_names()
    matches = names.match_names(spellings, iso, names.read_aliases())
    names.require_all_matched(matches)
    happiness, who, cities = (names.add_codes(t, matches) for t in (happiness, who, cities))

    # 3. Consistency
    # [C5] The World Bank's life expectancy wins. We only count how often WHO disagrees.
    countries = consistency.complete_countries(iso)
    world_bank, groups = consistency.keep_known_countries(world_bank, countries["iso3"])
    shared, conflicts = consistency.compare_sources(
        world_bank[world_bank["field"] == "life_expectancy"],
        who[who["field"] == "life_expectancy"],
        limit=3,
    )

    # 4 and 5. Errors and gaps
    yearly, yearly_changes = clean_yearly(happiness, who, world_bank)
    countries = countries[countries["iso3"].isin(yearly["iso3"])]  # [C2]
    climate, other_places = consistency.keep_known_countries(climate, countries["iso3"])
    climate = consistency.keep_years(climate)
    consistency.require_unique(climate, ["iso3", "year", "month"])
    if climate.isna().any(axis=None):
        # [G9]
        raise ValueError("The climate data has gaps, which this pipeline does not handle.")
    cities, _ = consistency.keep_known_countries(cities, countries["iso3"])
    rows_read["cities_in_scope"] = len(cities)
    cities, city_matches, city_changes = clean_cities(cities, sources.read_places(), sources.read_alpha2())

    # 6. One table per database table
    country_year = yearly.pivot(index=["iso3", "year"], columns="field", values="value")
    country_year = country_year[YEAR_FIELDS].reset_index()
    country_year["population"] = country_year["population"].round().astype("Int64")
    cities = cities[["name", "iso3", "geonames_id", "latitude", "longitude", *CITY_FIELDS, "enough_data"]]
    cities.insert(0, "city_id", range(1, len(cities) + 1))
    cities = places.add_parts(cities, places.read_parts())  # [P6]
    cities = cities[["city_id", "name", "iso3", "geonames_id", "latitude", "longitude", "part_of",
                     *CITY_FIELDS, "enough_data"]]
    regions = consistency.region_table(countries)
    tables = {
        "region": regions,
        "country": consistency.country_table(countries, regions),
        "country_year": country_year,
        "climate": climate.sort_values(["iso3", "year", "month"]),
        "city": cities,
    }
    changes = pd.concat([yearly_changes, city_changes], ignore_index=True)
    changes["year"] = changes["year"].astype("Int64")
    columns = ["table", "iso3", "year", "city", "field", "action", "original", "new"]
    changes = changes[columns].sort_values(["table", "field", "iso3", "year", "city"])

    values = (
        int(country_year[YEAR_FIELDS].notna().sum().sum())
        + 2 * len(climate)
        + int(cities[CITY_FIELDS].notna().sum().sum())
    )
    actions = {key: int(n) for key, n in changes["action"].value_counts().items()}
    summary = {
        "fingerprint": fingerprint(tables),
        "rows_read": rows_read,
        "rows_written": {name: len(table) for name, table in tables.items()},
        "total_rows": sum(len(table) for table in tables.values()),
        "total_values": values,
        "original_values": values - actions["repaired"] - actions["filled"],
        "changes": actions,
        "names": {key: int(n) for key, n in matches["method"].value_counts().items()},
        "city_places": {
            **{key: int(n) for key, n in city_matches["method"].value_counts().items()},
            "ambiguous": int(city_matches["ambiguous"].sum()),
            "merged": int((city_matches["merged_into"] != "").sum()),
            "parts": int(cities["part_of"].notna().sum()),
        },
        "world_bank_groups_removed": len(groups),
        "climate_places_removed": len(other_places),
        "life_expectancy_shared": shared,
        "life_expectancy_conflicts": conflicts,
    }
    tables_and_logs = {**tables, "name_matches": matches, "city_matches": city_matches, "changes": changes}
    return tables_and_logs, summary


def main():
    tables, summary = clean()
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(CLEAN_DIR / f"{name}.csv", index=False, encoding="utf-8", lineterminator="\n")
    (CLEAN_DIR / "summary.json").write_text(json.dumps(summary, indent=2), "utf-8")
    print(json.dumps(summary, indent=2))
    print(f"\nClean data is in {CLEAN_DIR}")


if __name__ == "__main__":
    main()
