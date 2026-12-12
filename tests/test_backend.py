"""The API: every endpoint answers, refuses bad parameters, and agrees with the database.

Skipped when the database is not loaded: run python etl/load.py first.
"""

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend import catalog, db
from backend.app import app

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def database():
    try:
        db.run("indicators")
    except (psycopg.OperationalError, psycopg.errors.UndefinedTable) as error:
        pytest.skip(f"database not loaded: {error}")


def test_options():
    body = client.get("/api/options").json()
    assert len(body["indicators"]) == 16 and len(body["regions"]) == 17 and len(body["countries"]) == 217
    assert set(body["presets"]) == {"Balanced", "Family", "Career"}
    adult = next(i for i in body["indicators"] if i["key"] == "adult_mortality")
    assert (adult["first_year"], adult["last_year"]) == (2000, 2015)
    without_cities = [c for c in body["countries"] if c["cities"] == 0]
    assert 0 < len(without_cities) < 20  # COUNT(city_id) can be 0; COUNT(*) never is


def test_the_catalog_agrees_with_the_view():
    with psycopg.connect() as connection:
        view = dict(connection.execute("SELECT DISTINCT indicator, higher_is_better FROM YearlyValue"))
    assert view == {key: better for key, (_, _, better) in catalog.INDICATORS.items()}


def test_presets_use_only_indicators_that_can_be_ranked():
    for weights in catalog.PRESETS.values():
        assert set(weights) <= catalog.RANKABLE and all(1 <= w <= 5 for w in weights.values())


def test_rank_with_a_preset():
    body = client.post("/api/rank", json={"weights": catalog.PRESETS["Balanced"], "year": 2023}).json()
    assert len(body["ranked"]) + len(body["not_ranked"]) == 217
    assert body["ranked"][0]["rank"] == 1 and body["ranked"][0]["country"] == "Kuwait"


@pytest.mark.parametrize(
    "weights", [{"happiness": 6}, {"population": 3}, {"weather": 2}, {"happiness": 0}, {}]
)
def test_rank_refuses_bad_weights(weights):
    assert client.post("/api/rank", json={"weights": weights}).status_code == 422


def test_search_for_a_safe_country_with_a_mild_dry_january():
    filters = {"year": 2022, "max_homicide_rate": 2, "month": 1, "min_temp": 10, "max_temp": 20, "max_rain": 60}
    rows = client.get("/api/search", params=filters).json()
    assert len(rows) == 10 and {"MAR", "OMN", "HKG"} <= {row["iso3"] for row in rows}
    assert client.get("/api/search", params={"month": 13}).status_code == 422


def test_cities_show_what_a_borough_belongs_to():
    rows = client.get("/api/cities", params={"iso3": "zaf"}).json()
    assert {row["city"]: row["part_of"] for row in rows}["Soweto"] == "Johannesburg"


def test_compare_needs_two_to_four_countries():
    assert client.get("/api/compare", params={"countries": ["ISR"]}).status_code == 422
    body = client.get("/api/compare", params={"countries": ["isr", "prt"], "year": 2022}).json()
    assert len(body["climate"]) == 24 and body["indicators"]


def test_trends_with_the_region_leader():
    body = client.get("/api/trends", params={"iso3": "ISR", "indicator": "life_expectancy"}).json()
    assert len(body["years"]) == 35 and len(body["leaders"]) >= 35
    assert client.get("/api/trends", params={"iso3": "ISR", "indicator": "weather"}).status_code == 422


def test_similar_countries():
    rows = client.get("/api/similar", params={"iso3": "ISR", "year": 2022}).json()
    assert len(rows) == 5 and "ISR" not in {row["iso3"] for row in rows}


@pytest.mark.parametrize(
    "path, params",
    [
        ("/api/cities", {"iso3": "XYZ"}),
        ("/api/trends", {"iso3": "XYZ", "indicator": "happiness"}),
        ("/api/similar", {"iso3": "XYZ"}),
        ("/api/compare", {"countries": ["ISR", "XYZ"]}),
    ],
)
def test_an_unknown_country_is_refused(path, params):
    response = client.get(path, params=params)
    assert response.status_code == 404 and "XYZ" in response.json()["detail"]


@pytest.mark.parametrize(
    "path, params",
    [
        ("/api/cities", {"iso3": "ISRAEL"}),  # char(3) would cut it to ISR and answer for Israel
        ("/api/trends", {"iso3": "IS", "indicator": "happiness"}),
        ("/api/similar", {"iso3": "I5R"}),
        ("/api/compare", {"countries": ["ISR", "PORTUGAL"]}),
    ],
)
def test_a_code_that_is_not_three_letters_is_refused(path, params):
    assert client.get(path, params=params).status_code == 422


def test_compare_needs_two_different_countries():
    assert client.get("/api/compare", params={"countries": ["ISR", "isr"]}).status_code == 422
