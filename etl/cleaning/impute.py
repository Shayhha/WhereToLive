"""Step 5: fill missing values with KNN, written by us.

Yearly values: the neighbours are the same country's nearest years.
City rents:    the neighbours are the most similar cities of the same country.
"""

import numpy as np
import pandas as pd

# [G1] Yearly values
YEARS_K = 3  # neighbours
MAX_YEARS_AWAY = 3

# [G6] City rents
CITY_K = 5
MIN_SHARED_PRICES = 3  # prices both cities must have before we compare them
MIN_CITY_NEIGHBOURS = 3

# [G3] Never filled: happiness is what users compare, and for inflation KNN barely beats the mean.
NOT_FILLED = {"happiness", "inflation"}
# [G4] Filled only in a year when the country was surveyed.
SURVEY_FIELDS = {"social_support", "freedom", "corruption"}


def nearest_years(known, year, closest=1):
    """[G1] Average of the k nearest known years, or None when none is close enough.

    known: {year: value}. Distance is the difference in years. closest=2 skips the years right
    next to the gap, which lets validate.py measure the error for longer gaps.

    [G10] When the near years all lie on one side of the gap, as after a country's last real
    value, only the nearest one is used (k = 1). The others lie further back in time and would
    pull the estimate into the past, which matters for values that keep rising.
    """
    near = sorted((abs(y - year), y) for y in known if closest <= abs(y - year) <= MAX_YEARS_AWAY)
    if not near:
        return None
    one_side = all(y < year for _, y in near) or all(y > year for _, y in near)
    k = 1 if one_side else YEARS_K
    return float(np.mean([known[y] for _, y in near[:k]]))


def fill_years(values):
    """values: iso3, year, field, value, without the wrong values. Returns the new rows only.

    [G2] The new values are kept apart, so they are never neighbours of another gap.
    """
    surveyed = set(
        values.loc[values["field"] == "happiness", ["iso3", "year"]].itertuples(index=False, name=None)
    )
    rows = []
    for field, table in values.groupby("field"):
        if field in NOT_FILLED:
            continue
        # [G5] Do not go beyond the years that the source covers.
        years = range(table["year"].min(), table["year"].max() + 1)
        for iso3, country in table.groupby("iso3"):
            known = dict(zip(country["year"], country["value"]))
            for year in years:
                if year in known or (field in SURVEY_FIELDS and (iso3, year) not in surveyed):
                    continue
                value = nearest_years(known, year)
                if value is not None:
                    rows.append((iso3, year, field, value))
    return pd.DataFrame(rows, columns=["iso3", "year", "field", "value"])


def standardise(prices):
    """Log, then mean 0 and deviation 1, so that rent does not outweigh the price of a meal."""
    logs = np.log(prices.where(prices > 0))
    return (logs - logs.mean()) / logs.std()


def nearest_cities(cities, scaled, city, field):
    """Average price in the k most similar cities of the same country, or None.

    Euclidean distance over the other prices. Cities lack different prices, so the sum of
    squares is divided by how many prices the two cities share.
    """
    same_country = cities["iso3"] == cities.at[city, "iso3"]
    others = cities.index[same_country & cities[field].notna() & (cities.index != city)]
    features = [column for column in scaled if column != field]
    squares = (scaled.loc[others, features] - scaled.loc[city, features]) ** 2
    shared = squares.notna().sum(axis=1)
    enough = shared >= MIN_SHARED_PRICES
    distance = np.sqrt(squares.sum(axis=1)[enough] / shared[enough])
    nearest = distance.nsmallest(CITY_K).index
    if len(nearest) < MIN_CITY_NEIGHBOURS:
        return None
    return float(cities.loc[nearest, field].mean())


def fill_rents(cities, fields):
    """[G6] Fill a rent only when the city's other rent is known.

    [G7] The other prices are never filled.
    Without it, KNN was no better than the country's median. Returns {(city, field): value}.
    """
    scaled = standardise(cities[list(fields)])
    filled = {}
    for field, other in (("rent_center", "rent_outside"), ("rent_outside", "rent_center")):
        for city in cities.index[cities[field].isna() & cities[other].notna()]:
            value = nearest_cities(cities, scaled, city, field)
            if value is not None:
                filled[city, field] = value
    return filled
