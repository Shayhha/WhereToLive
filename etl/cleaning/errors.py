"""Step 4: find wrong values. Both functions only flag; clean.py empties what they flag.

An outlier is not always an error. Rwanda's life expectancy of 12.2 in 1994 is the genocide,
and a $0 ticket is free public transport, so each rule covers only fields where it was checked [E5].
"""

import pandas as pd

# [E2] Checked by hand: these values break sharply from the years around them.
WRONG_BY_HAND = {
    ("ITA", 2002, "physicians"),  # 9.34, between 3.49 and 3.60
    ("ATG", 1993, "physicians"),  # 3.03, between 0.92 and 0.76
}

# [E3] City prices: a country needs this many cities before we trust its median.
MIN_CITIES = 5


def flag_yearly(values):
    """True where a yearly value is wrong.

    [E1] Adult mortality has lost digits (316, 3, 295): flag below a third of the country's median.
    """
    is_mortality = values["field"] == "adult_mortality"
    median = values[is_mortality].groupby("iso3")["value"].median()
    lost_digit = is_mortality & (values["value"] * 3 < values["iso3"].map(median))
    keys = zip(values["iso3"], values["year"], values["field"])
    by_hand = pd.Series([key in WRONG_BY_HAND for key in keys], index=values.index)
    return lost_digit | by_hand


def flag_prices(cities, fields):
    """Table of True/False, one column per price.

    [E3] Compare with the country's median price (more than 10 times off), or with the world
    median when the country has too few cities (20 times above or 50 times below).
    A city where enough people reported prices is trusted, so it is never flagged.
    """
    flags = pd.DataFrame(False, index=cities.index, columns=list(fields))
    for field in fields:
        price = cities[field].where(cities[field] > 0)  # [E4] 0 can be real
        by_country = price.groupby(cities["iso3"])
        enough = by_country.transform("count") >= MIN_CITIES
        to_country = price / by_country.transform("median")
        to_world = price / price.median()
        flags[field] = (enough & ((to_country > 10) | (to_country < 1 / 10))) | (
            ~enough & ((to_world > 20) | (to_world < 1 / 50))
        )
    return flags.mul(~cities["enough_data"], axis=0)
