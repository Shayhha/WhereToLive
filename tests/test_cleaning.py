"""Small cases taken from the real data. Run with: python -m pytest"""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cleaning import consistency, errors, impute, names, places
from cleaning.similarity import jaccard, levenshtein, trigrams

ISO = pd.DataFrame(
    [
        ("IRN", "Iran (Islamic Republic of)"),
        ("IRQ", "Iraq"),
        ("KOR", "Korea, Republic of"),
        ("CIV", "Côte d'Ivoire"),
        ("ALA", "Åland Islands"),
        ("FLK", "Falkland Islands (Malvinas)"),
        ("USA", "United States of America"),
    ],
    columns=["iso3", "name"],
)


def match(name, aliases=None):
    row = names.match_names([name], ISO, aliases or {}).iloc[0]
    return row["iso3"], row["method"]


def yearly(field, values, iso3="AFG", start=2000):
    """Rows for consecutive years. None leaves a gap."""
    rows = [(iso3, start + i, field, v) for i, v in enumerate(values) if v is not None]
    return pd.DataFrame(rows, columns=["iso3", "year", "field", "value"])


# --- similarity


def test_trigrams_and_jaccard():
    assert trigrams("iran") == {"ira", "ran"}
    assert jaccard("iran", "iran") == 1
    assert jaccard("iran", "iraq") == pytest.approx(1 / 3)
    assert jaccard("", "") == 0


@pytest.mark.parametrize(
    "a, b, distance",
    [("iran", "iraq", 1), ("kitten", "sitting", 3), ("", "abc", 3), ("same", "same", 0)],
)
def test_levenshtein(a, b, distance):
    assert levenshtein(a, b) == levenshtein(b, a) == distance


# --- names


def test_each_stage_matches_what_it_should():
    assert match("Iraq") == ("IRQ", "exact")
    assert match("Cote d'Ivoire") == ("CIV", "normalised")
    assert match("Republic of Korea") == ("KOR", "sorted words")
    assert match("Ivory Coast", {"Ivory Coast": "CIV"}) == ("CIV", "manual")
    assert match("United States") == ("USA", "jaccard")


def test_iran_never_becomes_iraq():
    assert match("Iran") == ("", "unmatched")  # so a person must add it to aliases.csv
    assert match("Iran", {"Iran": "IRN"}) == ("IRN", "manual")


def test_falkland_islands_need_the_alias_list():
    assert match("Falkland Islands")[0] == "ALA"  # the mistake that Jaccard makes alone
    assert match("Falkland Islands", names.read_aliases()) == ("FLK", "manual")


def test_unmatched_names_stop_the_run():
    with pytest.raises(ValueError, match="Atlantis"):
        names.require_all_matched(names.match_names(["Atlantis"], ISO, {}))


def test_excluded_names_are_removed():
    matches = names.match_names(["Iraq", "Somaliland region"], ISO, {"Somaliland region": ""})
    table = pd.DataFrame({"country": ["Iraq", "Somaliland region"], "value": [1, 2]})
    assert names.add_codes(table, matches)["iso3"].tolist() == ["IRQ"]


def test_city_names_lose_the_stray_mark():
    assert names.clean_city_name("Al `Amarah") == "Al Amarah"


# --- city places (GeoNames)

ALPHA2 = {"USA": "US", "ESP": "ES", "COG": "CG", "COD": "CD", "SXM": "SX", "MAF": "MF"}
PLACES = pd.DataFrame(
    [  # geonames_id, name, other names, feature, country, state, population
        (5128581, "New York City", "NYC,Big Apple", "PPL", "US", "New York", 8_804_190),
        (5125771, "Manhattan", "", "PPLA2", "US", "New York", 1_487_536),
        (4274994, "Manhattan", "", "PPLA2", "US", "Kansas", 56_308),
        (3111108, "Salamanca", "", "PPLX", "ES", "Madrid", 147_707),
        (3111107, "Salamanca", "", "PPLA2", "ES", "Castille and León", 144_825),
        (2260535, "Brazzaville", "", "PPLC", "CG", "Brazzaville", 1_284_609),
        (2314302, "Kinshasa", "", "PPLC", "CD", "Kinshasa", 16_000_000),
    ],
    columns=["geonames_id", "name", "other_names", "feature", "country", "state", "population"],
).assign(ascii_name=lambda t: t["name"], latitude=0.0, longitude=0.0)


def place_of(city, iso3, decisions=None):
    cities = pd.DataFrame({"iso3": [iso3], "name": [city]})
    return places.match_cities(cities, PLACES, ALPHA2, decisions or {}).iloc[0]


def test_other_names_find_a_place():
    row = place_of("NYC", "USA")
    assert row["geonames_id"] == 5128581 and row["method"] == "other name"


def test_a_town_beats_a_district_with_the_same_name():
    assert place_of("Salamanca", "ESP")["geonames_id"] == 3111107  # not the bigger district


def test_without_a_decision_the_biggest_place_wins_and_the_name_is_flagged():
    row = place_of("Manhattan", "USA")
    assert row["geonames_id"] == 5125771 and row["ambiguous"]


def test_a_decision_by_hand_wins():
    row = place_of("Manhattan", "USA", {("USA", "Manhattan"): "4274994"})
    assert row["geonames_id"] == 4274994 and row["method"] == "by hand"


def test_a_city_in_the_other_congo_moves_there():
    assert place_of("Brazzaville", "COG")["iso3"] == "COG"
    row = place_of("Kinshasa", "COG")
    assert (row["iso3"], row["moved_from"], row["method"]) == ("COD", "COG", "other country")


def test_the_same_place_twice_keeps_the_row_with_more_prices():
    cities = pd.DataFrame(
        {
            "iso3": "MEX",
            "name": ["Ixtapa Zihuatanejo", "Zihuatanejo", "Acapulco"],
            "geonames_id": pd.array([4005270, 4005270, 3533462], dtype="Int64"),
            "rent_center": [412.55, 453.09, 500.0],
            "salary": [None, 721.97, 600.0],
            "enough_data": False,
        }
    )
    kept, merged = places.merge_same_places(cities, ["rent_center", "salary"])
    assert kept["name"].tolist() == ["Zihuatanejo", "Acapulco"]
    assert [(gone["name"], keeper["name"]) for gone, keeper in merged] == [("Ixtapa Zihuatanejo", "Zihuatanejo")]


def test_a_borough_points_to_its_city_and_both_must_exist():
    cities = pd.DataFrame({"city_id": [1, 2], "iso3": "USA", "name": ["Brooklyn", "New York"]})
    marked = places.add_parts(cities, {("USA", "Brooklyn"): "New York"})
    assert marked["part_of"].iloc[0] == 2 and pd.isna(marked["part_of"].iloc[1])
    with pytest.raises(ValueError, match="Queens"):
        places.add_parts(cities, {("USA", "Queens"): "New York"})


# --- consistency


def test_groups_are_not_countries():
    table = pd.DataFrame({"iso3": ["ISR", "ARB"], "value": [1, 2]})
    kept, removed = consistency.keep_known_countries(table, ["ISR"])
    assert kept["iso3"].tolist() == ["ISR"] and removed == ["ARB"]


def test_repeated_keys_stop_the_run():
    table = yearly("population", [1, 2])
    consistency.require_unique(table, ["iso3", "year"])
    with pytest.raises(ValueError):
        consistency.require_unique(table, ["iso3"])


# --- errors


def test_lost_digits_are_flagged():
    values = yearly("adult_mortality", [316, 3, 295, 290])
    assert errors.flag_yearly(values).tolist() == [False, True, False, False]


def test_real_outliers_are_kept():
    rwanda = yearly("life_expectancy", [42.1, 12.2, 42.4], iso3="RWA", start=1993)
    assert not errors.flag_yearly(rwanda).any()


def city_prices(prices, field="rent_center", iso3="IRN", enough_data=False):
    return pd.DataFrame({"iso3": iso3, field: prices, "enough_data": enough_data})


def test_impossible_prices_are_flagged_but_free_tickets_are_not():
    rents = city_prices([356.0, 340, 360, 350, 12608])
    assert errors.flag_prices(rents, ["rent_center"])["rent_center"].tolist() == [False] * 4 + [True]
    tickets = city_prices([2.0, 2, 2, 2, 0], "transport_ticket", "USA")
    assert not errors.flag_prices(tickets, ["transport_ticket"]).any(axis=None)


def test_mumbai_is_expensive_but_real():
    rents = city_prices([98.0, 95, 100, 99, 522], iso3="IND")
    assert not errors.flag_prices(rents, ["rent_center"]).any(axis=None)


def test_country_with_one_city_is_compared_with_the_world():
    cities = pd.concat(
        [city_prices([34.0] * 6, "internet", "FRA"), city_prices([485991.77], "internet", "SLB")],
        ignore_index=True,
    )
    assert errors.flag_prices(cities, ["internet"])["internet"].tolist() == [False] * 6 + [True]


def test_prices_with_enough_reports_are_trusted():
    prices = [34.0] * 6 + [715.63]
    few = city_prices(prices, "internet", "AFG")
    assert errors.flag_prices(few, ["internet"])["internet"].tolist() == [False] * 6 + [True]
    many = city_prices(prices, "internet", "AFG", enough_data=True)
    assert not errors.flag_prices(many, ["internet"]).any(axis=None)


# --- imputation


def test_nearest_years():
    known = {2000: 10.0, 2002: 20.0, 2003: 30.0, 2010: 99.0}
    assert impute.nearest_years(known, 2001) == pytest.approx(20)  # 2000, 2002 and 2003
    assert impute.nearest_years(known, 2006) == 30  # only 2003 is within 3 years
    assert impute.nearest_years({2000: 1.0}, 2004) is None


def test_after_the_last_real_year_only_the_nearest_counts():
    rising = {2018: 50.0, 2019: 60.0, 2020: 70.0}
    assert impute.nearest_years(rising, 2021) == 70  # not 60, the average of all three
    assert impute.nearest_years(rising, 2017) == 50  # the same before the first year
    assert impute.nearest_years({2018: 50.0, 2020: 70.0, 2021: 80.0}, 2019) == pytest.approx(200 / 3)


def test_gaps_are_filled_only_where_allowed():
    assert impute.fill_years(yearly("internet_users", [10, None, 20]))["value"].tolist() == [15]
    for field in impute.NOT_FILLED:
        assert impute.fill_years(yearly(field, [10, None, 20])).empty


def test_survey_answers_need_a_survey():
    survey = yearly("happiness", [5, 5, None, 5])  # no survey in 2002
    answers = yearly("freedom", [0.5, None, None, 0.7])
    filled = impute.fill_years(pd.concat([survey, answers], ignore_index=True))
    assert filled["year"].tolist() == [2001]


def test_rent_is_filled_only_when_the_other_rent_is_known():
    n = 8
    cities = pd.DataFrame(
        {
            "iso3": "ISR",
            "rent_center": np.linspace(800, 1500, n),
            "rent_outside": np.linspace(600, 1200, n),
            "salary": np.linspace(2000, 3000, n),
            "meal": np.linspace(12, 20, n),
            "internet": np.linspace(25, 35, n),
        }
    )
    cities.loc[0, "rent_center"] = np.nan
    cities.loc[1, ["rent_center", "rent_outside"]] = np.nan
    filled = impute.fill_rents(cities, ["rent_center", "rent_outside", "salary", "meal", "internet"])
    assert set(filled) == {(0, "rent_center")}
    # the 5 nearest cities with a known rent are rows 2 to 6
    assert filled[0, "rent_center"] == pytest.approx(cities.loc[2:6, "rent_center"].mean())


# --- documentation


def test_every_rule_is_documented_and_in_the_code():
    root = Path(__file__).resolve().parent.parent
    document = (root / "docs" / "cleaning_rules.md").read_text("utf-8")
    files = [root / "etl" / "clean.py", *(root / "etl" / "cleaning").glob("*.py")]
    code = "".join(file.read_text("utf-8") for file in files)
    documented = set(re.findall(r"^\| ([A-Z]\d+) \|", document, re.MULTILINE))
    assert documented == set(re.findall(r"\[([A-Z]\d+)\]", code))
