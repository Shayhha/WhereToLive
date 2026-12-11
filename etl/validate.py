"""Measure how good the cleaning is. Run it after clean.py.

    python etl/validate.py

1. Adult mortality: compare what we flagged and repaired with the official WHO data.
2. Yearly gaps: hide known values, fill them, and measure the error.
3. Series ends: the same for fills before a country's first or after its last real value.
4. City rents: the same, with the nearest cities.

Writes data/clean/validation.json. The random choices use fixed seeds, so every run is equal.
"""

import json

import numpy as np
import pandas as pd

from clean import CITY_FIELDS, CLEAN_DIR, YEAR_FIELDS
from cleaning import impute, sources

WRONG = 0.5  # a value is wrong when it is more than 50% away from the official one
HIDDEN_CITIES, CITY_ROUNDS = 300, 5


def check_mortality(country_year, changes):
    """Were the flagged values really wrong, and are the repaired ones better?"""
    key = ["iso3", "year"]
    flagged = changes[(changes["field"] == "adult_mortality") & (changes["action"] != "filled")]
    values = country_year[[*key, "adult_mortality"]].dropna()
    values = values.merge(flagged[[*key, "original"]], on=key, how="outer")
    values["is_flagged"] = values["original"].notna()
    values["before"] = values["original"].fillna(values["adult_mortality"])
    values = values.merge(sources.read_official_who("WHOSIS_000004"), on=key)

    is_wrong = (values["before"] / values["official"] - 1).abs() > WRONG
    repaired = values[values["is_flagged"] & values["adult_mortality"].notna()]
    caught = int((values["is_flagged"] & is_wrong).sum())
    return {
        "flagged": int(values["is_flagged"].sum()),
        "flagged_and_wrong": caught,
        "missed": int((is_wrong & ~values["is_flagged"]).sum()),
        "share_of_wrong_found": round(caught / int(is_wrong.sum()), 2),
        "repaired": len(repaired),
        "error_before": round((repaired["before"] - repaired["official"]).abs().mean(), 1),
        "error_after": round((repaired["adult_mortality"] - repaired["official"]).abs().mean(), 1),
    }


def check_years(country_year, changes):
    """Hide 10% of the known values of each field and estimate them from the nearest years.

    longer_gap also hides the years next to each value, because real gaps last several years.
    """
    estimated = changes[(changes["table"] == "CountryYear") & (changes["action"] != "removed")]
    estimated = set(estimated[["iso3", "year", "field"]].itertuples(index=False, name=None))
    results = {}
    for field in YEAR_FIELDS:
        table = country_year[["iso3", "year", field]].dropna()
        known = {
            (iso3, year): float(value)
            for iso3, year, value in table.itertuples(index=False, name=None)
            if (iso3, year, field) not in estimated
        }
        keys = list(known)
        random = np.random.default_rng(1)
        hidden = [keys[i] for i in random.choice(len(keys), len(keys) // 10, replace=False)]
        hidden_set = set(hidden)
        left, everything = {}, {}
        for (iso3, year), value in known.items():
            everything.setdefault(iso3, {})[year] = value
            if (iso3, year) not in hidden_set:
                left.setdefault(iso3, {})[year] = value
        mean = np.mean([value for years in left.values() for value in years.values()])
        short, longer = [], []
        for iso3, year in hidden:
            truth = known[iso3, year]
            guess = impute.nearest_years(left.get(iso3, {}), year)
            if guess is not None:
                short.append(abs(guess - truth))
            guess = impute.nearest_years(everything[iso3], year, closest=2)
            if guess is not None:
                longer.append(abs(guess - truth))
        results[field] = {
            "knn": float(np.mean(short)),
            "knn_longer_gap": float(np.mean(longer)),
            "overall_mean": float(np.mean([abs(known[key] - mean) for key in hidden])),
        }
    return results


def check_series_ends(country_year, changes):
    """Fills before a country's first or after its last real value see real years on one side.

    Hide each country's first and last real value, and estimate it from the years 1 to 3 after or
    before it, as such a fill would be made. Only for the fields that we fill.
    """
    estimated = changes[(changes["table"] == "CountryYear") & (changes["action"] != "removed")]
    filled_fields = set(estimated.loc[estimated["action"] == "filled", "field"])
    estimated = set(estimated[["iso3", "year", "field"]].itertuples(index=False, name=None))
    results = {}
    for field in [f for f in YEAR_FIELDS if f in filled_fields]:
        real = {}
        for iso3, year, value in country_year[["iso3", "year", field]].dropna().itertuples(index=False):
            if (iso3, year, field) not in estimated:
                real.setdefault(iso3, {})[year] = float(value)
        mean = np.mean([value for years in real.values() for value in years.values()])
        knn, overall = [], []
        for years in real.values():
            for target, after in ((max(years), False), (min(years), True)):
                for gap in (1, 2, 3):
                    side = {y: v for y, v in years.items() if (y >= target + gap if after else y <= target - gap)}
                    guess = impute.nearest_years(side, target)
                    if guess is not None:
                        knn.append(abs(guess - years[target]))
                        overall.append(abs(mean - years[target]))
        results[field] = {"knn": float(np.mean(knn)), "overall_mean": float(np.mean(overall))}
    return results


def check_rents(cities, changes):
    """Hide known rents and estimate them from similar cities. Average of several rounds."""
    cities = cities.copy()
    estimated = changes[(changes["table"] == "City") & changes["action"].isin(["filled", "repaired"])]
    position = {key: i for i, key in zip(cities.index, zip(cities["iso3"], cities["name"]))}
    for row in estimated.itertuples():
        cities.at[position[row.iso3, row.city], row.field] = np.nan

    rents = ["rent_center", "rent_outside"]
    all_three = [*rents, "salary"]
    return {
        "other_rent_known": {f: _hide_prices(cities, f, [f], rents) for f in rents},
        "no_rent_or_salary": {f: _hide_prices(cities, f, all_three, all_three) for f in all_three},
    }


def _hide_prices(cities, field, hide, needed):
    rounds = []
    candidates = cities.index[cities[needed].notna().all(axis=1)]
    for seed in range(CITY_ROUNDS):
        random = np.random.default_rng(seed)
        chosen = random.choice(candidates, HIDDEN_CITIES, replace=False)
        test = cities.copy()
        test.loc[chosen, hide] = np.nan
        scaled = impute.standardise(test[CITY_FIELDS])
        knn = pd.Series({city: impute.nearest_cities(test, scaled, city, field) for city in chosen})
        knn = knn.dropna().astype(float)
        truth = cities.loc[knn.index, field]
        median = test.groupby("iso3")[field].transform("median")[knn.index]
        rounds.append(
            {
                "knn": (knn - truth).abs().mean(),
                "knn_percent_off": ((knn - truth).abs() / truth).median() * 100,
                "country_median": (median - truth).abs().mean(),
                "country_median_percent_off": ((median - truth).abs() / truth).median() * 100,
                "overall_mean": (test[field].mean() - truth).abs().mean(),
            }
        )
    return {key: round(value, 1) for key, value in pd.DataFrame(rounds).mean().items()}


def main():
    country_year = pd.read_csv(CLEAN_DIR / "country_year.csv")
    changes = pd.read_csv(CLEAN_DIR / "changes.csv")
    # Merged and moved cities log a name or a code there; the checks below need only numbers.
    for column in ("original", "new"):
        changes[column] = pd.to_numeric(changes[column], errors="coerce")
    # keep_default_na=False for text: no city or code may turn into a missing value.
    empty = {field: [""] for field in CITY_FIELDS}
    cities = pd.read_csv(CLEAN_DIR / "city.csv", keep_default_na=False, na_values=empty)
    result = {
        "adult_mortality": check_mortality(country_year, changes),
        "yearly_gaps": check_years(country_year, changes),
        "series_ends": check_series_ends(country_year, changes),
        "city_rents": check_rents(cities, changes),
    }
    (CLEAN_DIR / "validation.json").write_text(json.dumps(result, indent=2), "utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
