"""Run the whole pipeline on the real data and check what the database will require.

Skipped when the raw data is missing: run python etl/download.py first.
"""

import pytest

import clean
from cleaning import sources

pytestmark = pytest.mark.skipif(
    not (sources.RAW_DIR / "climate" / "monthly.json").exists(), reason="raw data not downloaded"
)


@pytest.fixture(scope="module")
def result():
    return clean.clean()


def test_row_and_value_counts(result):
    """The numbers in docs/spec.md. If a source was updated, they may change."""
    _, summary = result
    assert summary["rows_written"] == {
        "region": 17,
        "country": 217,
        "country_year": 7576,
        "climate": 91140,
        "city": 4840,
    }
    assert summary["total_values"] == 294856
    assert summary["changes"] == {"filled": 6345, "repaired": 450, "removed": 36, "moved": 4, "merged": 1}


def test_primary_keys(result):
    tables, _ = result
    keys = {
        "region": ["region_id"],
        "country": ["iso3"],
        "country_year": ["iso3", "year"],
        "climate": ["iso3", "year", "month"],
        "city": ["city_id"],
    }
    for name, key in keys.items():
        assert tables[name][key].notna().all(axis=None), name
        assert not tables[name].duplicated(key).any(), name
    assert not tables["city"].duplicated(["iso3", "name"]).any()


def test_foreign_keys(result):
    tables, _ = result
    codes = set(tables["country"]["iso3"])
    for name in ("country_year", "climate", "city"):
        assert set(tables[name]["iso3"]) <= codes, name
    assert set(tables["country"]["region_id"]) <= set(tables["region"]["region_id"])


def test_known_values(result):
    tables, _ = result
    years = tables["country_year"].set_index(["iso3", "year"])
    assert years.at[("RWA", 1994), "life_expectancy"] < 13  # real, must survive
    assert years.at[("ITA", 2002), "physicians"] < 4  # was 9.34
    assert years.at[("ATG", 1993), "physicians"] < 1.2  # was 3.03
    assert years.loc["NAM"].shape[0] == 35  # Namibia's code "NA" is not a missing value
    cities = tables["city"].set_index(["iso3", "name"])
    assert ("SLB", "Honiara") in cities.index and cities["internet"].max() < 1000
    assert cities.at[("AFG", "Kabul"), "internet"] == 715.63  # high, but enough people reported it
    assert (cities.loc["LUX", "transport_ticket"] == 0).any()  # free transport is kept


def test_one_row_per_place(result):
    tables, _ = result
    cities = tables["city"]
    found = cities["geonames_id"].dropna()
    assert found.is_unique and len(found) > 4700
    by_name = cities.set_index(["iso3", "name"])
    assert by_name.at[("USA", "Manhattan"), "geonames_id"] == 4274994  # Kansas, by its prices
    assert ("MEX", "Zihuatanejo") in by_name.index and ("MEX", "Ixtapa Zihuatanejo") not in by_name.index
    assert ("COD", "Kinshasa") in by_name.index  # the source wrote "Congo" for both Congos
    assert by_name.at[("USA", "Brooklyn"), "part_of"] == by_name.at[("USA", "New York"), "city_id"]


def test_country_names_are_everyday_names(result):
    """[C7] No official long forms such as "Korea, Republic of", and no name twice."""
    tables, _ = result
    countries = tables["country"].set_index("iso3")["name"]
    assert countries.is_unique
    assert not countries.str.contains(r",|\(", regex=True).any()
    assert countries["KOR"] == "South Korea" and countries["VEN"] == "Venezuela"
