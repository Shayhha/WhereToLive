"""The WhereToLive API: one endpoint per screen. Every answer comes from SQL in sql/queries/.

    uvicorn backend.app:app --reload        then open http://localhost:8000/docs

The API checks the parameters and passes them on; the database does the work.
"""

import json
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

from . import catalog, db

app = FastAPI(title="WhereToLive", description="Rank and compare countries and cities to live in.")

Importance = Annotated[int, Field(ge=0, le=5)]
Year = Annotated[int, Query(ge=1990, le=2024)]
# A country code is exactly 3 letters. The database column is char(3), which would quietly cut
# "ISRAEL" to "ISR", so a longer code is refused here instead.
Iso3 = Annotated[str, StringConstraints(pattern="^[A-Za-z]{3}$", to_upper=True)]


def known(*codes):
    """Refuse a country code that is not in the database, instead of answering with no rows."""
    unknown = sorted(set(codes) - {row["iso3"] for row in db.run("countries")})
    if unknown:
        raise HTTPException(404, f"No country with the code {', '.join(unknown)}")


@app.exception_handler(psycopg.OperationalError)
def database_unreachable(request, error):
    detail = "The database is not reachable. Start PostgreSQL, check .env and run python etl/load.py."
    return JSONResponse(status_code=503, content={"detail": detail})


@app.get("/api/options")
def options():
    """What the screens offer: indicators with their years, presets, regions and countries."""
    years = {row["indicator"]: row for row in db.run("indicators")}
    indicators = [
        {
            "key": key,
            "label": label,
            "unit": unit,
            "higher_is_better": better,
            "first_year": years[key]["first_year"],
            "last_year": years[key]["last_year"],
        }
        for key, (label, unit, better) in catalog.INDICATORS.items()
    ]
    countries = db.run("countries")
    regions = sorted({(row["region_id"], row["region"]) for row in countries}, key=lambda r: r[1])
    return {
        "indicators": indicators,
        "presets": catalog.PRESETS,
        "regions": [{"region_id": region_id, "name": name} for region_id, name in regions],
        "countries": countries,
    }


class RankRequest(BaseModel):
    weights: dict[str, Importance]  # how much each indicator matters, 0 to 5
    year: int = Field(2023, ge=1990, le=2024)
    region_id: int | None = None  # show one region; the ranks stay world ranks


@app.post("/api/rank")
def rank(request: RankRequest):
    """Countries ordered by what matters to the user, and the ones that cannot be ranked."""
    unknown = set(request.weights) - catalog.RANKABLE
    if unknown:
        raise HTTPException(422, f"These cannot be ranked: {', '.join(sorted(unknown))}")
    if not any(request.weights.values()):
        raise HTTPException(422, "Give at least one indicator an importance above 0.")
    parameters = {
        "weights": json.dumps(request.weights),
        "year": request.year,
        "region_id": request.region_id,
    }
    return {"ranked": db.run("rank", parameters), "not_ranked": db.run("not_ranked", parameters)}


@app.get("/api/search")
def search(
    year: Year = 2022,
    region_id: int | None = None,
    min_happiness: float | None = None,
    min_gdp: float | None = None,
    min_life_expectancy: float | None = None,
    max_unemployment: float | None = None,
    max_homicide_rate: float | None = None,
    month: Annotated[int | None, Query(ge=1, le=12)] = None,
    min_temp: float | None = None,
    max_temp: float | None = None,
    max_rain: float | None = None,
):
    """Countries that pass every filter that is set. Climate is a 10-year average."""
    return db.run(
        "search",
        {
            "year": year,
            "region_id": region_id,
            "min_happiness": min_happiness,
            "min_gdp": min_gdp,
            "min_life_expectancy": min_life_expectancy,
            "max_unemployment": max_unemployment,
            "max_homicide_rate": max_homicide_rate,
            "month": month,
            "min_temp": min_temp,
            "max_temp": max_temp,
            "max_rain": max_rain,
        },
    )


@app.get("/api/cities")
def cities(
    max_rent: float | None = None,
    iso3: Annotated[Iso3 | None, Query()] = None,
    only_enough_data: bool = False,
    name: Annotated[str | None, Query(max_length=60)] = None,
):
    """Cities by rent, with what is left of a salary, and the city a borough belongs to."""
    if iso3:
        known(iso3)
    parameters = {"max_rent": max_rent, "iso3": iso3,
                  "only_enough_data": only_enough_data, "name": name.strip() or None if name else None}
    return db.run("cities", parameters)


@app.get("/api/compare")
def compare(countries: Annotated[list[Iso3], Query(min_length=2, max_length=4)], year: Year = 2022):
    """2 to 4 countries side by side with their region's average, and their typical weather."""
    countries = list(dict.fromkeys(countries))  # the same country twice counts once
    if len(countries) < 2:
        raise HTTPException(422, "Choose at least 2 different countries.")
    known(*countries)
    parameters = {"countries": countries, "year": year}
    return {"indicators": db.run("compare", parameters), "climate": db.run("compare_climate", parameters)}


@app.get("/api/trends")
def trends(iso3: Annotated[Iso3, Query()], indicator: str):
    """One indicator of a country over the years, its region's average, and the region's leader."""
    if indicator not in catalog.INDICATORS:
        raise HTTPException(422, f"Unknown indicator: {indicator}")
    known(iso3)
    parameters = {"iso3": iso3, "indicator": indicator}
    return {"years": db.run("trends", parameters), "leaders": db.run("region_leader", parameters)}


@app.get("/api/similar")
def similar(iso3: Annotated[Iso3, Query()], year: Year = 2022):
    """The 5 countries most like this one in a year."""
    known(iso3)
    return db.run("similar", {"iso3": iso3, "year": year})


# The built frontend (npm run build) is served from the same address, so the demo needs one command.
FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
