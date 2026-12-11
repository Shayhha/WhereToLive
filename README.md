# WhereToLive

> Final project for the **Data Management** course (Fall 26-27).

The project is a database application built on real-world public data. The focus is on **data cleaning and integration**, a **valid relational schema** (primary keys, foreign keys, constraints, normal forms), **indexes** and **meaningful SQL**. The UI is kept simple.

**Status:** we chose 🌍 **WhereToLive**, an application that helps decide where to live, using country, climate and city data. Downloading, cleaning, loading the data into PostgreSQL and the SQL queries work. The application is not built yet.

- [docs/design.md](docs/design.md): **start here.** What each table means, the parts to build, and how we satisfy the requirements
- [sql/schema.sql](sql/schema.sql): the 5 database tables, and one view
- [sql/queries](sql/queries): the SQL behind every screen
- [docs/cleaning_rules.md](docs/cleaning_rules.md): every cleaning rule, why we chose it and where the code is
- [docs/spec.md](docs/spec.md): datasets, every cleaning decision with its evidence, SQL schema and ranking formula
- [docs/report.md](docs/report.md): the course report, updated after each step

## Candidate ideas (easiest → medium)

The ranking considers how much **data cleaning** each needs, how complex the **schema** is, and roughly how long it takes to **build and finish** with AI coding agents (Claude).

| Rank | Idea | Cleaning | Schema | Time* | Demo appeal |
|---|---|---|---|---|---|
| 1 | 🌍 **WhereToLive**: country quality-of-life | 🟢 Easy | 🟢 Easy (4 tables) | ~1–1.5 wk | Medium |
| 2 | 🎮 **GameScope**: video game sales and ratings | 🟡 Easy–medium | 🟢 Easy (5 tables) | ~1.5–2 wk | High |
| 3 | 🎵 **ChartTrack**: music charts and Spotify features | 🟡 Medium | 🟡 Easy–medium (5 tables) | ~2 wk | High |
| 4 | ⚽ **ScoutDB**: football player scouting | 🔴 Medium (hardest) | 🟡 Easy–medium (5 tables) | ~2–2.5 wk | High |

\* Rough estimate for two people working part-time with Claude. It covers cleaning, schema, app and report.

### 1. 🌍 WhereToLive: country quality-of-life
Compare countries on happiness, life expectancy, GDP and education over the years. Users can rank countries with custom weights and filter by region. **Data:** World Happiness Report, WHO Life Expectancy, World Bank indicators. **Main challenge:** mapping inconsistent country names ("Korea, Rep." vs "South Korea") to ISO codes, and filling missing values with KNN imputation, which is the lecture's own example. The fastest and safest option, though less exciting to demo.
→ [Full details](project_ideas.md#idea-a-wheretolive-country-quality-of-life)

### 2. 🎮 GameScope: video game sales and ratings
Explore games by platform, genre, year and publisher. See best-sellers per region and compare critic scores with sales. **Data:** two VGChartz sales datasets and Metacritic scores (Kaggle). **Main challenge:** matching the same game across sources ("The Witcher 3: Wild Hunt" vs "Witcher 3"), standardising platform and publisher labels, and handling missing scores ("tbd"). Closest in structure to the lecturer's example project, and very intuitive to demo.
→ [Full details](project_ideas.md#idea-b-gamescope-video-game-sales-and-ratings)

### 3. 🎵 ChartTrack: music charts and Spotify features
Look up a song or artist and see its Billboard Hot 100 history, Spotify audio features and Grammy record. Look at trends such as "are hits getting shorter?". **Data:** Billboard Hot 100 (about 330k weekly rows), Spotify tracks, Grammy Awards (Kaggle). **Main challenge:** cleaning titles ("Remastered 2009", "Radio Edit"), splitting "feat." artist credits into a many-to-many table, matching artist names ("Beyoncé" vs "Beyonce"), and handling duplicate Spotify versions.
→ [Full details](project_ideas.md#idea-c-charttrack-music-charts-and-spotify-features)

### 4. ⚽ ScoutDB: football player scouting
Search players by position, age, value and rating, and find "undervalued" players (high EA FC rating, low market value). **Data:** Transfermarkt (Kaggle, updated weekly) and EA Sports FC 25 ratings. **Main challenge:** matching players across sources ("K. Mbappé" vs "Kylian Mbappé Lottin"), club name variants and conflicting values between sources. The most impressive demo, but the hardest matching.
→ [Full details](project_ideas.md#idea-d-scoutdb-football-player-scouting)

## What's in `project_ideas.md`

For each idea:
- concept and app features
- datasets, with Kaggle names and links
- ER outline and full SQL DDL (primary keys, foreign keys, `CHECK` and `UNIQUE` constraints)
- design reasoning tied to functional dependencies and normal forms
- detailed cleaning challenges, mapped to lecture topics
- proposed indexes
- sample queries
- risks

It also has a summary of the course requirements and a side-by-side comparison table.

## Build the database

You need Python 3.11 or newer and PostgreSQL 18 running.

1. Install the packages: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and write your own PostgreSQL password in it. Git ignores `.env`, so the password stays on your computer.
3. Run:

```
python etl/download.py
python etl/clean.py
python etl/load.py
```

**Did we get the same data?** `clean.py` prints a `fingerprint`. Ours is **`dcd9c43aa970`**. If yours is different, a source was probably updated: compare `data/raw/manifest.json` on both computers.

`load.py` creates the database `wheretolive` and should report 103,790 rows. Running it again rebuilds the 5 tables from the clean files.

To see the queries at work, run `python sql/demo.py`. To check the cleaning, the constraints and the queries, run `python etl/validate.py` and `python -m pytest`.

`download.py` fetches all datasets into `data/raw/` (about 71 MB, most of it the GeoNames list of places) and needs no Kaggle account. `clean.py` writes one CSV per table into `data/clean/`, plus a list of every change. `validate.py` measures how accurate the cleaning is.

## Tech stack

PostgreSQL 18 · Python (pandas) for cleaning · FastAPI backend with handwritten SQL · React and TypeScript frontend.

## Next steps

- [x] Pick an idea
- [x] Choose the datasets and measure their problems
- [x] Write and test the cleaning pipeline
- [x] Write the database tables
- [x] Write and test the script that loads the database
- [x] Review the design and the tables
- [x] Write and test the SQL queries
- [ ] Follow the [work order](docs/spec.md#10-work-order)
