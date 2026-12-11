"""Step 2b: entity resolution for cities. Give every city one place from GeoNames.

The city file has only a name and a country. GeoNames, a public list of places, gives every place
an id, its other names, its state, coordinates and population, as the ISO list does for
countries. Then "NYC" and "New York City" are one place, and the database can refuse a place
that appears twice (UNIQUE geonames_id). A key on (country, name) alone cannot: it only compares
the text.

Marks such as [P1] are rule IDs, explained in docs/cleaning_rules.md.
"""

import csv
from collections import defaultdict
from pathlib import Path

import pandas as pd

from .names import normalise

DECISIONS = Path(__file__).with_name("city_places.csv")
PARTS = Path(__file__).with_name("city_parts.csv")
DISTRICT = "PPLX"  # GeoNames: a section of a populated place, such as a neighbourhood
BIG = 10_000  # [P4] a second fitting place this large makes a name ambiguous

# [P7] The city file writes both Congos as "Congo", and both halves of Saint Martin as
# "Sint Maarten". Our country matching reads these as the Republic of the Congo and Sint
# Maarten, so Kinshasa landed in the wrong country. A city that GeoNames cannot find there is
# looked up in the other country.
SHARED_COUNTRY_NAMES = {"COG": "COD", "SXM": "MAF"}


def read_decisions():
    """(iso3, city) -> GeoNames id, chosen by hand. An empty id means: no place fits."""
    with open(DECISIONS, encoding="utf-8", newline="") as file:
        return {(row["iso3"], row["city"]): row["geonames_id"] for row in csv.DictReader(file)}


def read_parts():
    """(iso3, city) -> the city it is a borough or district of, checked by hand."""
    with open(PARTS, encoding="utf-8", newline="") as file:
        return {(row["iso3"], row["city"]): row["part_of"] for row in csv.DictReader(file)}


def index_places(places):
    """(country, normalised name) -> places. Main names and other names are kept apart."""
    main, other = defaultdict(list), defaultdict(list)
    for place in places.itertuples(index=False):
        keys = {normalise(place.name), normalise(place.ascii_name)} - {""}
        for key in keys:
            main[place.country, key].append(place)
        for name in filter(None, place.other_names.split(",")):
            key = normalise(name)
            if key and key not in keys:
                other[place.country, key].append(place)
    return main, other


def describe(place):
    return f"{place.name}, {place.state or place.country} ({place.population:,})"


def match_cities(cities, places, alpha2, decisions):
    """One row per city, in the same order: iso3, city, geonames_id and how it was found.

    iso3 is the city's country after [P7]; moved_from is the country it had before, if any.

    [P1] Same country and the same name after normalising. Other names count only when no main
         name fits, so "NYC" finds New York City.
    [P2] When several places fit, prefer a town over a district of a bigger place, then the
         largest. A cost-of-living site lists towns: "Salamanca" is the city, not the district
         of Madrid with the same name.
    [P3] A decision written by hand wins, such as Manhattan in Kansas.
    [P4] A name is ambiguous when two fitting places have 10,000 people or more. These are listed
         for a person to check.
    """
    codes = {*cities["iso3"], *SHARED_COUNTRY_NAMES.values()}
    main, other = index_places(places[places["country"].isin({alpha2[iso3] for iso3 in codes})])
    by_id = {place.geonames_id: place for place in places.itertuples(index=False)}
    unknown = [key for key, gid in decisions.items() if gid and int(gid) not in by_id]
    if unknown:
        raise ValueError(f"city_places.csv names GeoNames ids that do not exist: {unknown}")

    rows = []
    for iso3, city in zip(cities["iso3"], cities["name"]):
        key, country = (alpha2[iso3], normalise(city)), iso3
        fits = {p.geonames_id: p for p in main.get(key) or other.get(key) or []}
        if not fits and iso3 in SHARED_COUNTRY_NAMES and (iso3, city) not in decisions:  # [P7]
            other_country = SHARED_COUNTRY_NAMES[iso3]
            other_key = (alpha2[other_country], normalise(city))
            fits = {p.geonames_id: p for p in main.get(other_key) or other.get(other_key) or []}
            if fits:
                key, country = other_key, other_country
        ranked = sorted(fits.values(), key=lambda p: (p.feature != DISTRICT, p.population), reverse=True)
        if (iso3, city) in decisions:
            gid = decisions[iso3, city]
            place, method = (by_id[int(gid)] if gid else None), "by hand"
        elif ranked:
            place = ranked[0]
            method = "other country" if country != iso3 else "main name" if key in main else "other name"
        else:
            place, method = None, "not found"
        others = [p for p in ranked if place is None or p.geonames_id != place.geonames_id]
        rows.append(
            {
                "iso3": country,
                "moved_from": iso3 if country != iso3 else "",
                "city": city,
                "geonames_id": place.geonames_id if place else None,
                "place": describe(place) if place else "",
                "latitude": place.latitude if place else None,
                "longitude": place.longitude if place else None,
                "method": method,
                "ambiguous": sum(p.population >= BIG for p in fits.values()) >= 2,
                "other_places": "; ".join(describe(p) for p in others[:3]),
            }
        )
    matches = pd.DataFrame(rows, index=cities.index)
    matches["geonames_id"] = matches["geonames_id"].astype("Int64")
    return matches


def merge_same_places(cities, fields):
    """[P5] Two rows that are one place: keep the row with more prices and delete the other.

    cities needs a geonames_id column. Returns the kept rows and a list of (deleted, kept) rows.
    """
    found = cities[cities["geonames_id"].notna()]
    order = found.assign(prices=found[fields].notna().sum(axis=1)).sort_values(
        ["geonames_id", "prices", "enough_data", "name"], ascending=[True, False, False, True]
    )
    repeated = order[order.duplicated("geonames_id", keep=False)]
    merged = []
    for _, same in repeated.groupby("geonames_id"):
        kept = same.iloc[0]
        merged += [(row, kept) for _, row in same.iloc[1:].iterrows()]
    deleted = [row.name for row, _ in merged]
    return cities.drop(index=deleted), merged


def add_parts(cities, parts):
    """[P6] part_of: the city_id of the city that this one is a borough or district of.

    Only from the list checked by hand. Both cities must exist, or the run stops.
    """
    ids = dict(zip(zip(cities["iso3"], cities["name"]), cities["city_id"]))
    missing = [(iso3, name) for (iso3, name), whole in parts.items()
               if (iso3, name) not in ids or (iso3, whole) not in ids]
    if missing:
        raise ValueError(f"city_parts.csv names cities that are not in the data: {missing}")
    part_of = [ids[iso3, parts[iso3, name]] if (iso3, name) in parts else None
               for iso3, name in zip(cities["iso3"], cities["name"])]
    return cities.assign(part_of=pd.array(part_of, dtype="Int64"))
