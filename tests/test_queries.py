"""Check the SQL queries by computing the same answers again with pandas.

Skipped when the database is not loaded: run python etl/load.py first.
"""

import json
import re
from fractions import Fraction

import numpy as np
import pandas as pd
import psycopg
import pytest

import demo
from clean import CLEAN_DIR

LOWER_IS_BETTER = {"homicide_rate", "unemployment"}

# Calculations use only SQL from the course. What only passes data to and from the screens may
# use more: JSON for the weights, lists of countries, ROUND and LIMIT.
NOT_FROM_THE_COURSE = {
    "a window function": r"\bOVER\s*\(",
    "LATERAL": r"\bLATERAL\b",
    "FILTER": r"\bFILTER\s*\(",
    "CASE": r"\bCASE\b",
    "STDDEV": r"\bSTDDEV",
}


@pytest.fixture(scope="module")
def connection():
    try:
        with demo.connect() as connection:
            connection.execute("SELECT 1 FROM YearlyValue LIMIT 1")
            yield connection
    except (psycopg.OperationalError, psycopg.errors.UndefinedTable) as error:
        pytest.skip(f"database not loaded: {error}")


@pytest.fixture(scope="module")
def years():
    return pd.read_csv(CLEAN_DIR / "country_year.csv")


def run(connection, name, **changes):
    return demo.run(connection, name, {**demo.EXAMPLES[name], **changes})


def test_every_query_has_an_example():
    assert {path.stem for path in demo.QUERIES.glob("*.sql")} == set(demo.EXAMPLES)


def test_calculations_use_sql_from_the_course():
    for path in [*demo.QUERIES.glob("*.sql"), demo.ROOT / "sql" / "schema.sql"]:
        lines = path.read_text("utf-8").splitlines()
        code = "\n".join(line.split("--")[0] for line in lines)  # comments may name anything
        for name, pattern in NOT_FROM_THE_COURSE.items():
            assert not re.search(pattern, code, re.IGNORECASE), f"{path.name} uses {name}"


def expected_ranking(years, weights, year=2023):
    """The ranking rule, in pandas: 0 to 100 per indicator, 100 for the best and 0 for the worst,
    among the countries that lack at most one chosen indicator. Returns exact scores as fractions."""
    values = years[years["year"] == year].set_index("iso3")[list(weights)]
    allowed = 1 if len(weights) > 1 else 0
    values = values[values.isna().sum(axis=1) <= allowed]
    scores = {}
    for iso3, row in values.iterrows():
        total, importance = Fraction(0), 0
        for field, weight in weights.items():
            if pd.isna(row[field]):
                continue
            column = values[field].dropna()
            column = -column if field in LOWER_IS_BETTER else column
            worse = int((column < column[iso3]).sum())
            total += weight * (Fraction(100 * worse, len(column) - 1) if len(column) > 1 else 100)
            importance += weight
        scores[iso3] = total / importance
    return scores


def test_ranking(connection, years):
    weights = {"happiness": 5, "gdp_per_person": 2, "homicide_rate": 4, "unemployment": 1}
    result = run(connection, "rank", weights=json.dumps(weights)).set_index("iso3")
    expected = pd.Series({iso3: float(score) for iso3, score in expected_ranking(years, weights).items()})

    assert set(result.index) == set(expected.index)
    assert np.allclose(result["score"].astype(float), expected[result.index], atol=0.051)
    assert result["rank"].is_monotonic_increasing and result["rank"].iloc[0] == 1
    for details in result["details"]:
        for one in details.values():
            assert 0 <= one["score"] <= 100 and 1 <= one["place"] <= one["of"]


def test_a_country_may_lack_one_indicator(connection):
    result = run(connection, "rank").set_index("iso3")
    assert result.at["VEN", "missing"] == ["gdp_per_person"]  # the World Bank has no GDP for Venezuela
    assert "gdp_per_person" not in result.at["VEN", "details"]
    assert result.at["NOR", "missing"] is None


def test_tied_scores_share_a_rank(connection, years):
    """Countries with the same score, as shown to one decimal, must get the same rank."""
    shown = {iso3: round(float(score), 1) for iso3, score in expected_ranking(years, json.loads(demo.BALANCED)).items()}
    expected = {iso3: 1 + sum(other > score for other in shown.values()) for iso3, score in shown.items()}

    result = run(connection, "rank").set_index("iso3")["rank"].to_dict()
    assert result == expected
    assert len(set(shown.values())) < len(shown)  # this year really has ties


def test_importance_zero_means_ignored(connection):
    one = run(connection, "rank", weights='{"happiness": 5}')
    two = run(connection, "rank", weights='{"happiness": 5, "inflation": 0}')
    assert one.equals(two)


def test_region_filter_keeps_world_ranks(connection):
    world = run(connection, "rank")
    region_id = connection.execute("SELECT region_id FROM Region WHERE name = 'Western Asia'").fetchone()[0]
    region = run(connection, "rank", region_id=region_id)
    expected = world[world["region"] == "Western Asia"].reset_index(drop=True)
    assert len(region) > 5 and region.equals(expected)


def test_every_country_is_ranked_or_explained(connection):
    ranked, missing = run(connection, "rank"), run(connection, "not_ranked")
    assert len(ranked) + len(missing) == 217
    assert not set(ranked["iso3"]) & set(missing["iso3"])
    assert missing["missing"].map(len).min() > 0


def test_search(connection, years):
    result = run(connection, "search").set_index("iso3")
    climate = pd.read_csv(CLEAN_DIR / "climate.csv")
    january = climate[climate["year"].between(2013, 2022) & (climate["month"] == 1)]
    mean = january.groupby("iso3")[["temperature", "rainfall"]].mean()
    mild = mean[mean["temperature"].between(10, 20) & (mean["rainfall"] <= 60)].index
    safe = years[(years["year"] == 2022) & (years["homicide_rate"] <= 2)]["iso3"]
    assert set(result.index) == set(mild) & set(safe) and len(result) > 0
    assert np.allclose(result["temperature"].astype(float), mean.loc[result.index, "temperature"], atol=0.051)


def test_search_without_filters_returns_every_country_of_that_year(connection, years):
    result = run(connection, "search", **demo.NO_FILTERS)
    assert set(result["iso3"]) == set(years[years["year"] == 2022]["iso3"])


def test_cities(connection):
    result = run(connection, "cities", max_rent=700, iso3="ISR", only_enough_data=False)
    cities = pd.read_csv(CLEAN_DIR / "city.csv", keep_default_na=False, na_values=[""])
    expected = cities[(cities["iso3"] == "ISR") & (cities["rent_center"] <= 700)].set_index("city_id")
    left = expected["salary"] - expected["rent_center"] - expected["utilities"] - expected["internet"]
    assert set(result["city_id"]) == set(expected.index) and len(result) > 0
    actual = result.set_index("city_id")["left_over"].astype(float)
    assert np.allclose(actual, left[actual.index], equal_nan=True)
    assert actual.dropna().is_monotonic_decreasing


def test_cities_by_name(connection):
    parameters = {**demo.EXAMPLES["cities"], "max_rent": None, "only_enough_data": False, "name": "YORK"}
    result = demo.run(connection, "cities", parameters)
    assert set(result["city"]) >= {"New York", "York"}
    assert result["city"].str.lower().str.contains("york").all()


def test_cities_show_the_city_a_borough_belongs_to(connection):
    result = run(connection, "cities", max_rent=None, iso3="ZAF", only_enough_data=False)
    part_of = result.set_index("city")["part_of"]
    assert part_of["Soweto"] == "Johannesburg" and part_of["Johannesburg"] is None
    assert len(result) < 100  # every South African city, so the limit cut nothing


def test_compare_keeps_missing_values(connection, years):
    result = run(connection, "compare", countries=["ISR", "QAT"])
    israel = years[(years["iso3"] == "ISR") & (years["year"] == 2022)].iloc[0]
    for row in result[result["iso3"] == "ISR"].itertuples():
        if row.value is not None:
            assert float(row.value) == pytest.approx(israel[row.indicator])
    qatar = result[result["iso3"] == "QAT"].set_index("indicator")
    assert qatar.at["happiness", "value"] is None  # no survey in 2022
    assert qatar.at["happiness", "region_average"] is not None


def test_compare_climate_has_twelve_months_per_country(connection):
    assert run(connection, "compare_climate").groupby("iso3").size().to_dict() == {"ISR": 12, "PRT": 12}


def test_trends(connection, years):
    result = run(connection, "trends", indicator="happiness").set_index("year")
    country = pd.read_csv(CLEAN_DIR / "country.csv").set_index("iso3")["region_id"]
    table = years[years["iso3"].map(country) == country["ISR"]].dropna(subset="happiness")
    mean = table.groupby("year")["happiness"].mean()
    assert result.index.tolist() == mean.index.tolist()
    assert np.allclose(result["region_average"].astype(float), mean, atol=0.0051)


def test_region_leader_is_the_best_value_of_the_region_each_year(connection, years):
    result = run(connection, "region_leader", indicator="homicide_rate")  # lower is better
    country = pd.read_csv(CLEAN_DIR / "country.csv").set_index("iso3")["region_id"]
    table = years[years["iso3"].map(country) == country["ISR"]].dropna(subset="homicide_rate")
    best = table.groupby("year")["homicide_rate"].transform("min")
    expected = table[table["homicide_rate"] == best]
    assert set(zip(result["year"], result["iso3"])) == set(zip(expected["year"], expected["iso3"]))


def test_countries_without_cities_count_zero(connection):
    result = run(connection, "countries").set_index("iso3")["cities"]
    cities = pd.read_csv(CLEAN_DIR / "city.csv", keep_default_na=False)["iso3"].value_counts()
    assert len(result) == 217 and (result == 0).any()
    assert result.to_dict() == {iso3: cities.get(iso3, 0) for iso3 in result.index}


def test_similar(connection, years):
    fields = ["gdp_per_person", "life_expectancy", "unemployment", "internet_users"]
    table = years[years["year"] == 2022].set_index("iso3")[fields].dropna()
    scaled = (table - table.mean()) / table.std()
    distance = np.sqrt(((scaled - scaled.loc["ISR"]) ** 2).sum(axis=1)).drop("ISR")
    result = run(connection, "similar").set_index("iso3")["distance"].astype(float)
    assert result.index.tolist() == distance.nsmallest(5).index.tolist()
    assert np.allclose(result, distance[result.index], atol=0.0051)
