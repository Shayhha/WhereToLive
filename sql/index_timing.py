"""Measure what the indexes of sql/schema.sql do for the application's queries.

    python sql/index_timing.py            median of 25 runs per query
    python sql/index_timing.py --runs 5   quicker

Each query runs with EXPLAIN ANALYZE, first with the indexes and then without them. The indexes are
dropped inside a transaction that is rolled back, so the database is left exactly as it was.
The script also lists every index in the database, including those PostgreSQL makes by itself for
primary keys and UNIQUE constraints.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo  # noqa: E402  the example values of every query
from psycopg import sql  # noqa: E402

OUR_INDEXES = ["idx_countryyear_year", "idx_climate_month_year", "idx_city_rent"]

# (what the query answers, query file, its parameters)
CASES = [
    ("Countries with a mild, dry January over 10 years", "search", demo.EXAMPLES["search"]),
    ("Rank countries on 6 indicators for one year", "rank", demo.EXAMPLES["rank"]),
    ("Countries that cannot be ranked", "not_ranked", demo.EXAMPLES["not_ranked"]),
    ("Similar countries in one year", "similar", demo.EXAMPLES["similar"]),
    ("Cities with rent up to $150", "cities", {**demo.EXAMPLES["cities"], "max_rent": 150, "only_enough_data": False}),
    ("Cities with rent up to $800", "cities", {**demo.EXAMPLES["cities"], "max_rent": 800, "only_enough_data": False}),
    ("Weather of 2 countries over 10 years", "compare_climate", demo.EXAMPLES["compare_climate"]),
    ("A country against its region over the years", "trends", demo.EXAMPLES["trends"]),
]


def indexes_in(plan):
    """The names of the indexes a plan reads, found anywhere in its tree."""
    found = set()
    if isinstance(plan, dict):
        if "Index Name" in plan:
            found.add(plan["Index Name"])
        for value in plan.values():
            found |= indexes_in(value)
    elif isinstance(plan, list):
        for item in plan:
            found |= indexes_in(item)
    return found


def measure(connection, name, parameters, runs):
    """The median execution time in ms, and the indexes the plan used."""
    text = "EXPLAIN (ANALYZE, FORMAT JSON) " + (demo.QUERIES / f"{name}.sql").read_text("utf-8")
    times, used = [], set()
    for _ in range(runs):
        plan = connection.execute(sql.SQL(text), parameters).fetchone()[0]
        plan = plan if isinstance(plan, list) else json.loads(plan)
        times.append(plan[0]["Execution Time"])
        used = indexes_in(plan)
    return statistics.median(times), used


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=25)
    runs = parser.parse_args().runs

    with demo.connect() as connection:
        print("Every index in the database:\n")
        print("| Table | Index | Columns | Made by |\n|---|---|---|---|")
        for table, index, definition in connection.execute(
            "SELECT tablename, indexname, indexdef FROM pg_indexes WHERE schemaname = 'public' "
            "ORDER BY tablename, indexname"
        ):
            columns = definition[definition.rindex("(") + 1 : -1]
            made_by = "us (schema.sql)" if index in OUR_INDEXES else "PostgreSQL, for a key"
            print(f"| {table} | {index} | {columns} | {made_by} |")

        results = []
        for label, name, parameters in CASES:
            results.append([label, *measure(connection, name, parameters, runs)])
        connection.rollback()
        for index in OUR_INDEXES:  # dropped only inside this transaction
            connection.execute(sql.SQL("DROP INDEX {}").format(sql.Identifier(index)))
        for row, (label, name, parameters) in zip(results, CASES):
            row.append(measure(connection, name, parameters, runs)[0])
        connection.rollback()  # the indexes are back

    print(f"\nMedian of {runs} runs, in ms:\n")
    print("| Query | Without our indexes | With them | Indexes the plan reads |\n|---|---|---|---|")
    for label, with_them, used, without in results:
        names = ", ".join(f"`{u}`" for u in sorted(used)) or "none (reads whole tables)"
        print(f"| {label} | {without:.2f} | **{with_them:.2f}** | {names} |")


if __name__ == "__main__":
    main()
