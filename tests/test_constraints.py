"""Try changes that the database must refuse, and check what its update and delete rules do.

Every change is undone at the end of its test, so the database stays as load.py left it.
Skipped when the database is not loaded: run python etl/load.py first.
"""

import psycopg
import pytest
from psycopg import errors

import demo

# A change the database must refuse, and the error it must give.
BAD_CHANGES = {
    "duplicate country-year": (
        "INSERT INTO CountryYear (iso3, year) VALUES ('ISR', 2020)",
        errors.UniqueViolation,
    ),
    "unknown country": (
        "INSERT INTO CountryYear (iso3, year) VALUES ('ZZZ', 2020)",
        errors.ForeignKeyViolation,
    ),
    "negative GDP": (
        "UPDATE CountryYear SET gdp_per_person = -1 WHERE iso3 = 'ISR' AND year = 2020",
        errors.CheckViolation,
    ),
    "month 13": (
        "INSERT INTO Climate (iso3, year, month, temperature, rainfall)"
        " VALUES ('ISR', 2020, 13, 20, 10)",
        errors.CheckViolation,
    ),
    "duplicate city": (
        "INSERT INTO City (name, iso3, enough_data)"
        " SELECT name, iso3, TRUE FROM City WHERE city_id = 1",
        errors.UniqueViolation,
    ),
    "rent of 0": (
        "UPDATE City SET rent_center = 0 WHERE city_id = 1",
        errors.CheckViolation,
    ),
    "survey answer without a happiness score": (
        "UPDATE CountryYear SET happiness = NULL, freedom = 0.5 WHERE iso3 = 'ISR' AND year = 2020",
        errors.CheckViolation,
    ),
    "deleting a region in use": (
        "DELETE FROM Region WHERE region_id = (SELECT region_id FROM Country WHERE iso3 = 'ISR')",
        errors.ForeignKeyViolation,
    ),
    "a year that cannot be real": (
        "INSERT INTO CountryYear (iso3, year) VALUES ('ISR', 1899)",
        errors.CheckViolation,
    ),
    "the same place twice, under another name": (
        "UPDATE City SET geonames_id = (SELECT geonames_id FROM City WHERE iso3 = 'USA' AND name = 'New York')"
        " WHERE iso3 = 'USA' AND name = 'Brooklyn'",
        errors.UniqueViolation,
    ),
    "a city that is part of itself": (
        "UPDATE City SET part_of = city_id WHERE iso3 = 'USA' AND name = 'Brooklyn'",
        errors.CheckViolation,
    ),
    "part of a city that does not exist": (
        "UPDATE City SET part_of = -1 WHERE iso3 = 'USA' AND name = 'Brooklyn'",
        errors.ForeignKeyViolation,
    ),
    "a latitude without a longitude": (
        "UPDATE City SET longitude = NULL WHERE iso3 = 'USA' AND name = 'New York'",
        errors.CheckViolation,
    ),
}

COUNTRY_TABLES = ("CountryYear", "Climate", "City")


@pytest.fixture(scope="module")
def connection():
    try:
        with demo.connect() as connection:
            connection.autocommit = True  # each test opens its own transaction and undoes it
            connection.execute("SELECT COUNT(*) FROM City")
            yield connection
    except (psycopg.OperationalError, psycopg.errors.UndefinedTable) as error:
        pytest.skip(f"database not loaded: {error}")


def rows_of(connection, iso3):
    """How many rows each table holds for one country."""
    return {
        table: connection.execute(f"SELECT COUNT(*) FROM {table} WHERE iso3 = %s", [iso3]).fetchone()[0]
        for table in COUNTRY_TABLES
    }


@pytest.mark.parametrize("change", list(BAD_CHANGES))
def test_bad_changes_are_refused(connection, change):
    statement, error = BAD_CHANGES[change]
    with pytest.raises(error):
        with connection.transaction(force_rollback=True):
            connection.execute(statement)


def test_a_new_year_needs_no_schema_change(connection):
    with connection.transaction(force_rollback=True):
        connection.execute("INSERT INTO CountryYear (iso3, year) VALUES ('ISR', 2025)")
        connection.execute(
            "INSERT INTO Climate (iso3, year, month, temperature, rainfall)"
            " VALUES ('ISR', 2025, 1, 14.5, 120)"
        )


def test_changing_a_code_changes_it_everywhere(connection):
    """Our climate source writes Kosovo as KSV, the others as XKX."""
    with connection.transaction(force_rollback=True):
        before = rows_of(connection, "XKX")
        connection.execute("UPDATE Country SET iso3 = 'KSV' WHERE iso3 = 'XKX'")
        assert rows_of(connection, "KSV") == before
        assert rows_of(connection, "XKX") == dict.fromkeys(COUNTRY_TABLES, 0)
    assert min(before.values()) > 0  # Kosovo has rows in all three tables


def test_deleting_a_city_keeps_its_boroughs_as_cities(connection):
    """ON DELETE SET NULL: Brooklyn stays, but no longer points to a city."""
    part_of = "SELECT part_of FROM City WHERE iso3 = 'USA' AND name = 'Brooklyn'"
    with connection.transaction(force_rollback=True):
        assert connection.execute(part_of).fetchone()[0] is not None
        connection.execute("DELETE FROM City WHERE iso3 = 'USA' AND name = 'New York'")
        assert connection.execute(part_of).fetchone() == (None,)


def test_deleting_a_country_deletes_its_rows(connection):
    with connection.transaction(force_rollback=True):
        assert min(rows_of(connection, "XKX").values()) > 0
        connection.execute("DELETE FROM Country WHERE iso3 = 'XKX'")
        assert rows_of(connection, "XKX") == dict.fromkeys(COUNTRY_TABLES, 0)
