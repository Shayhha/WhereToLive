# Project Ideas: Full Details

This file describes 4 candidate projects for the Data Management course project (Fall 26-27). Each one includes the app concept, datasets, schema (ER outline and SQL DDL), cleaning challenges, indexes, sample queries and the main risks.

The ideas are ordered from **easiest to medium**. This file is kept as a record of how we chose; the [README](../../README.md) describes the project we built.

---

## Contents

- [What the project requires](#what-the-project-requires)
- [Course topics to show off](#course-topics-to-show-off)
- [Shared approach (all ideas)](#shared-approach-all-ideas)
- [Idea A: WhereToLive (country quality-of-life)](#idea-a-wheretolive-country-quality-of-life)
- [Idea B: GameScope (video game sales and ratings)](#idea-b-gamescope-video-game-sales-and-ratings)
- [Idea C: ChartTrack (music charts and Spotify features)](#idea-c-charttrack-music-charts-and-spotify-features)
- [Idea D: ScoutDB (football player scouting)](#idea-d-scoutdb-football-player-scouting)
- [Side-by-side comparison](#side-by-side-comparison)

---

## What the project requires

From `Data_management___Project_2627A.pdf`:

| # | Requirement | What it means for us |
|---|---|---|
| 1 | Real-world data | Public sources such as Kaggle, data.gov, NYC OpenData or UCI. Other sources are allowed. |
| 2 | Data management challenge | At least one non-trivial challenge: integrating several sources, detecting duplicates, or handling missing values |
| 3 | Database design | Primary keys, foreign keys, integrity constraints, and the reasons for major design decisions |
| 4 | Database implementation | A real relational DBMS with enough data to be realistic, plus constraints and indexes |
| 5 | SQL functionality | Meaningful SQL: joins, aggregation, subqueries |
| 6 | Application | A simple app for working with the data. **Data management matters more than the UI.** |

**Deliverables:** a report of up to 5 pages (overview, data sources, challenges, design, representative queries), a GitHub repository, and an evaluation meeting with a demo.

**The lecturer's sample project ("HikeSmart", end of `Cleaning.pdf`)** shows the expected scale:

- About 5 tables: Trail, Region, POI, Review, and a Trail–POI junction table.
- A `CHECK` constraint and one index.
- One join query with `GROUP BY` and `ORDER BY`.
- The cleaning challenge is matching the same trail across sources: "Mount Meron Loop" / "Mt. Meron Trail" / "Har Meron".

All four ideas below are sized to match it.

## Course topics to show off

| Lecture | Topic | How to show it |
|---|---|---|
| Lecture 2–3 | Joins, `GROUP BY`/`HAVING`, outer joins, subqueries, NULL semantics | Query set in the app and report |
| design1 | ER diagrams, keys, relationship multiplicity, weak entities, constraints (`PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, `UNIQUE`, `ON DELETE`) | ER diagram plus DDL |
| design2 / design3 | Functional dependencies, BCNF, 3NF, decomposition that doesn't lose information | One "design rationale" paragraph: list the functional dependencies of the raw CSV, then show the decomposition |
| Cleaning | Missing values (default, mean, KNN imputation), selection bias, inclusion dependencies, functional-dependency violations, repairs, matching records across sources (q-grams, Jaccard, Levenshtein) | The cleaning pipeline and the "matching report" |

## Shared approach (all ideas)

**Tech stack:**
- **DBMS:** PostgreSQL. `EXPLAIN ANALYZE` makes index speed-ups visible. SQLite also works if you need something simpler.
- **ETL and cleaning:** Python with `pandas`. For string similarity use `rapidfuzz` (Levenshtein, Jaccard, token-set ratio) and `unidecode` to strip accents.
- **App:** Streamlit or Flask. Keep it thin: forms that call parameterised SQL.

**Suggested repo layout:**

```
data/raw/          # original downloads (git-ignored if large)
data/clean/        # output of the cleaning step
etl/               # 01_load.py, 02_clean.py, 03_match.py, 04_insert.py
sql/schema.sql     # DDL: tables, constraints
sql/indexes.sql    # indexes (+ EXPLAIN ANALYZE before/after notes)
sql/queries.sql    # representative queries for report and app
app/               # Streamlit/Flask app
docs/              # ER diagram, report drafts, matching report
```

**Pipeline:** download → profile (count nulls, distinct values, duplicates) → clean and standardise → match records across sources (logged) → load into staging tables → insert into the final schema → add indexes → app.

**Tip:** record every cleaning decision with counts, e.g. "412 titles matched exactly, 1,203 matched fuzzily (score ≥ 90), 57 resolved by hand, 300 left unmatched." That table goes straight into the report's challenges section and answers the lecturer's likely questions at the evaluation meeting.

> ⚠️ We chose **WhereToLive**. Its datasets were downloaded and checked, and [docs/spec.md](../spec.md) replaces the Idea A section below. Dataset names and sizes for the other ideas were **not** all verified.

---

## Idea A: WhereToLive (country quality-of-life)

**Difficulty:** cleaning 🟢 easy · schema 🟢 easy · implementation 🟢 fastest (about 1–1.5 weeks part-time with Claude)

### Concept
Compare countries on happiness, life expectancy, GDP, education and other indicators over the years. Users can:
- filter by region and year range
- see one country's trends over time
- rank countries by a custom weighted score (e.g. 40% happiness, 30% life expectancy, 30% GDP)
- find "countries similar to X"

### Data sources
| Source | Where | Contents |
|---|---|---|
| World Happiness Report | Kaggle `unsdsn/world-happiness` (2015–2019) and `jainaru/world-happiness-report-2024-yearly-updated` (2005–2024) | Happiness score, GDP per capita, social support, freedom, generosity, corruption |
| WHO Life Expectancy | Kaggle `kumarajarshi/life-expectancy-who` | Life expectancy, adult mortality, schooling, BMI, alcohol, health spending (known to be messy) |
| World Bank WDI | [data.worldbank.org](https://data.worldbank.org) (CSV per indicator, or the `wbgapi` Python package) | GDP, population, CO₂, internet use, etc., with ISO3 codes |
| *(helper)* ISO 3166 country list | e.g. GitHub `lukes/ISO-3166-Countries-with-Regional-Codes` | The reference list of ISO3 codes and regions that every name is mapped to |

### ER outline
- `Region` 1 — N `Country`
- `Country` N — M `Indicator` through `Measurement`, which records each year's value

### Schema (DDL)
```sql
CREATE TABLE Region (
  region_id   SERIAL PRIMARY KEY,
  name        VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE Country (
  iso3        CHAR(3) PRIMARY KEY,
  name        VARCHAR(100) NOT NULL UNIQUE,
  region_id   INT NOT NULL REFERENCES Region(region_id)
);

CREATE TABLE Indicator (
  indicator_id SERIAL PRIMARY KEY,
  code         VARCHAR(40) NOT NULL UNIQUE,   -- e.g. 'life_expectancy'
  name         VARCHAR(120) NOT NULL,
  unit         VARCHAR(30),
  source       VARCHAR(40) NOT NULL CHECK (source IN ('WHR','WHO','WorldBank'))
);

CREATE TABLE Measurement (
  iso3         CHAR(3) REFERENCES Country(iso3) ON DELETE CASCADE,
  indicator_id INT REFERENCES Indicator(indicator_id),
  year         SMALLINT CHECK (year BETWEEN 1990 AND 2030),
  value        NUMERIC NOT NULL,
  is_imputed   BOOLEAN NOT NULL DEFAULT FALSE,   -- tracks values we filled in
  PRIMARY KEY (iso3, indicator_id, year)
);
```

**Design rationale to discuss:** the "long" layout (one row per country, indicator and year) versus the "wide" layout (one column per indicator):
- Long is more flexible: adding an indicator doesn't change the schema, and missing values are simply absent rows instead of NULLs.
- Wide makes queries simpler.
- Either way, explain how the raw CSV's functional dependencies (country → region; country + year → all indicators) lead to the decomposition.

### Cleaning challenges
1. **Matching country names to ISO3 codes:** "Korea, Rep." / "South Korea" / "Republic of Korea"; "Türkiye" / "Turkey"; "Côte d'Ivoire" / "Cote d'Ivoire"; "Congo (Kinshasa)" / "Democratic Republic of the Congo"; "Hong Kong S.A.R. of China"; "Taiwan Province of China". Use exact match → alias table → fuzzy match → manual list, and log how many names each step resolved.
2. **Missing values:** WHO has gaps in GDP, population and Hepatitis B. Use KNN imputation (neighbours = same region, closest years), which is the lecture's example. Mark filled values with `is_imputed`, and discuss the selection bias you'd get by dropping countries with gaps.
3. **Values that break the rules:** the WHO file has implausible values, such as population figures that are off by orders of magnitude and BMI below 10. Detect them with `CHECK`-style rules and fix or delete them (the lecture's update-based vs deletion-based repair).
4. **Inconsistent column names and scales between years:** WHR columns are renamed between the 2015 and 2019 files.
5. **Inclusion dependency:** every `Measurement.iso3` must exist in `Country`. Report the rows that failed this check before cleaning.

### Indexes
```sql
CREATE INDEX idx_meas_indicator_year ON Measurement(indicator_id, year);
CREATE INDEX idx_country_region ON Country(region_id);
```

### Sample queries
- Top 10 happiest countries in 2023, with their life expectancy (join and pivot through subqueries).
- Average happiness per region per year (`GROUP BY region, year`).
- Countries whose life expectancy grew more than 5 years since 2005 (self-join on `Measurement`).
- Regions with more than 5 countries above a happiness of 7 (`HAVING`).
- Countries with no WHO data at all (outer join with `IS NULL`).

### Risks and notes
- The domain is less "fun" to demo, but this is the safest and quickest option.
- The country-name matching is real, but the set is small (about 200 countries), so some manual mapping is fine.

---

## Idea B: GameScope (video game sales and ratings)

**Difficulty:** cleaning 🟡 easy–medium · schema 🟢 easy · implementation 🟢 fast (about 1.5–2 weeks part-time with Claude)

### Concept
Explore video games by platform, genre, year and publisher. Users can:
- see best-sellers per region (NA, EU, JP)
- compare critic scores with sales
- see top publishers per console
- answer questions like "top-rated RPGs on Switch with more than 1M sales"

### Data sources
| Source | Where | Contents |
|---|---|---|
| VGChartz sales (original) | Kaggle `gregorut/videogamesales` | About 16.6k rows: name, platform, year, genre, publisher, NA/EU/JP/other sales (games with more than 100k sales) |
| VGChartz sales 2024 | Kaggle `asaniczka/video-game-sales-2024` | About 64k rows: newer data, adds developer, release date and critic score |
| Metacritic scores | Kaggle `rush4ratio/video-game-sales-with-ratings` (VGChartz merged with Metacritic), or a "Top Video Games 1995–2021 Metacritic" dataset | Critic score, user score, number of critics and users, ESRB rating |

### ER outline
- `Publisher` 1 — N `Game`
- `Game` N — M `Platform` through `Release`, which holds the year and per-region sales
- `Release` 1 — 0..1 `Score`. Scores are per platform because Metacritic rates each platform version separately.

### Schema (DDL)
```sql
CREATE TABLE Publisher (
  publisher_id SERIAL PRIMARY KEY,
  name         VARCHAR(120) NOT NULL UNIQUE
);

CREATE TABLE Platform (
  platform_id  SERIAL PRIMARY KEY,
  code         VARCHAR(10) NOT NULL UNIQUE,     -- canonical, e.g. 'PS4'
  name         VARCHAR(60) NOT NULL,            -- 'PlayStation 4'
  manufacturer VARCHAR(40) NOT NULL CHECK (manufacturer IN ('Sony','Nintendo','Microsoft','Sega','PC','Other'))
);

CREATE TABLE Game (
  game_id      SERIAL PRIMARY KEY,
  title        VARCHAR(200) NOT NULL,
  title_norm   VARCHAR(200) NOT NULL,           -- normalized title used for matching
  genre        VARCHAR(30) NOT NULL,
  publisher_id INT REFERENCES Publisher(publisher_id),
  UNIQUE (title_norm)
);

CREATE TABLE Release (
  game_id      INT REFERENCES Game(game_id) ON DELETE CASCADE,
  platform_id  INT REFERENCES Platform(platform_id),
  year         SMALLINT CHECK (year BETWEEN 1970 AND 2030),
  na_sales     NUMERIC(6,2) CHECK (na_sales >= 0),     -- millions
  eu_sales     NUMERIC(6,2) CHECK (eu_sales >= 0),
  jp_sales     NUMERIC(6,2) CHECK (jp_sales >= 0),
  other_sales  NUMERIC(6,2) CHECK (other_sales >= 0),
  PRIMARY KEY (game_id, platform_id)
);

CREATE TABLE Score (
  game_id       INT,
  platform_id   INT,
  critic_score  SMALLINT CHECK (critic_score BETWEEN 0 AND 100),
  critic_count  INT CHECK (critic_count >= 0),
  user_score    NUMERIC(3,1) CHECK (user_score BETWEEN 0 AND 10),
  user_count    INT CHECK (user_count >= 0),
  PRIMARY KEY (game_id, platform_id),
  FOREIGN KEY (game_id, platform_id) REFERENCES Release(game_id, platform_id) ON DELETE CASCADE
);
```

**Design rationale to discuss:**
- Total sales are *not* stored: they are derived from the regional columns (avoid redundancy, show it with a functional dependency).
- `Score` is a separate table because most releases have no score. That avoids many NULL columns in `Release`.
- Genre could be its own table if the sources disagree on genre labels.

### Cleaning challenges
1. **Matching titles across sources:** "The Witcher 3: Wild Hunt" / "Witcher 3"; "Pokémon Red" / "Pokemon Red Version"; "™" and "®"; "Call of Duty: Modern Warfare 3" vs the 2023 game with the same name (use the year to tell them apart). Normalise titles (lowercase, remove accents, strip punctuation and "the"), then use exact match → fuzzy match (Levenshtein / token-set ratio ≥ 90) with a check on year and platform.
2. **Platform labels:** "PS4" / "PlayStation 4" / "Sony PlayStation 4"; "X360" / "Xbox 360"; "PC" / "Windows". Build a lookup table to the canonical code.
3. **Publisher variants:** "SCEA" / "Sony Computer Entertainment" / "Sony Interactive Entertainment"; "Nintendo Co." / "Nintendo".
4. **Missing values:**
   - Year shows as "N/A" in about 270 rows. Fill it from the other source, or leave it NULL.
   - User score contains `"tbd"`. Convert it to NULL, not 0.
   - About half the releases have no critic score. Discuss the selection bias: scored games skew toward big titles.
5. **Duplicates:** the same game appears in both sales files with slightly different numbers. Pick a rule for which source wins (e.g. the newer source unless its value is NULL), which is an update-based repair.
6. **Scale mismatch:** user scores are on a 0–10 scale and critic scores on 0–100. Keep both, but document the difference.

### Indexes
```sql
CREATE INDEX idx_game_genre      ON Game(genre);
CREATE INDEX idx_release_year    ON Release(year);
CREATE INDEX idx_release_platform ON Release(platform_id);
CREATE INDEX idx_score_critic    ON Score(critic_score);
```

### Sample queries
- Top 10 best-selling games per platform (window function or a correlated subquery).
- Top-rated RPGs on Switch with total sales above 1M (join on 4 tables and filter on a derived sum).
- Average critic score per publisher, only for publishers with at least 20 scored releases (`HAVING`).
- Is there a link between critic score and sales? Average sales per score bucket (`CASE` and `GROUP BY`).
- Games released on 3 or more platforms (`GROUP BY game HAVING COUNT(*) >= 3`).
- Releases without a score (outer join): "hidden gems we know nothing about".

### Risks and notes
- The matching is real but manageable, because year and platform help confirm matches.
- The demo is the most intuitive of the four.

---

## Idea C: ChartTrack (music charts and Spotify features)

**Difficulty:** cleaning 🟡 medium · schema 🟡 easy–medium (has a many-to-many table) · implementation 🟡 about 2 weeks part-time with Claude

### Concept
Look up any song or artist and see:
- its Billboard Hot 100 history: peak position, weeks on chart, first and last week
- its Spotify audio features: danceability, energy, tempo, popularity
- its Grammy nominations and wins

Questions it can answer: "Which artists had the most #1s per decade?", "Have hits become shorter or more danceable since 1990?", "Did Grammy winners chart higher than other nominees?"

### Data sources
| Source | Where | Contents |
|---|---|---|
| Billboard Hot 100 | Kaggle `dhruvildave/billboard-the-hot-100-songs` | About 330k rows, one per week per chart position since 1958: date, rank, song, artist, last week, peak, weeks on chart |
| Spotify tracks | Kaggle `maharshipandya/-spotify-tracks-dataset` (about 114k tracks). Larger 600k-track variants exist if coverage is low. | Track and artist names, album, duration, popularity, explicit, danceability, energy, valence, tempo, genre |
| Grammy Awards | Kaggle `unanimad/grammy-awards` | Year, category, nominee (song or album), artist, winner flag |

### ER outline
- `Artist` N — M `Song` through `SongArtist`, which records the role: main or featured
- `Song` 1 — N `ChartEntry`. This is a weak entity: a chart week only exists for a song.
- `GrammyNomination` N — 1 `Artist`, and N — 0..1 `Song`. Album and "best new artist" categories have no song.

### Schema (DDL)
```sql
CREATE TABLE Artist (
  artist_id   SERIAL PRIMARY KEY,
  name        VARCHAR(150) NOT NULL,
  name_norm   VARCHAR(150) NOT NULL UNIQUE      -- normalized name used for matching
);

CREATE TABLE Song (
  song_id       SERIAL PRIMARY KEY,
  title         VARCHAR(250) NOT NULL,
  title_norm    VARCHAR(250) NOT NULL,
  duration_ms   INT CHECK (duration_ms > 0),
  explicit      BOOLEAN,
  popularity    SMALLINT CHECK (popularity BETWEEN 0 AND 100),
  danceability  NUMERIC(4,3) CHECK (danceability BETWEEN 0 AND 1),
  energy        NUMERIC(4,3) CHECK (energy BETWEEN 0 AND 1),
  valence       NUMERIC(4,3) CHECK (valence BETWEEN 0 AND 1),
  tempo         NUMERIC(6,2) CHECK (tempo > 0),
  spotify_id    VARCHAR(30) UNIQUE                -- NULL when the song has no Spotify match
);

CREATE TABLE SongArtist (
  song_id    INT REFERENCES Song(song_id) ON DELETE CASCADE,
  artist_id  INT REFERENCES Artist(artist_id) ON DELETE CASCADE,
  role       VARCHAR(10) NOT NULL CHECK (role IN ('main','featured')),
  PRIMARY KEY (song_id, artist_id)
);

CREATE TABLE ChartEntry (
  song_id    INT REFERENCES Song(song_id) ON DELETE CASCADE,
  week_date  DATE NOT NULL,
  rank       SMALLINT NOT NULL CHECK (rank BETWEEN 1 AND 100),
  PRIMARY KEY (song_id, week_date),
  UNIQUE (week_date, rank)                       -- one song per position per week
);

CREATE TABLE GrammyNomination (
  nom_id     SERIAL PRIMARY KEY,
  year       SMALLINT NOT NULL CHECK (year >= 1958),
  category   VARCHAR(150) NOT NULL,
  artist_id  INT REFERENCES Artist(artist_id),
  song_id    INT REFERENCES Song(song_id),       -- NULL for album / best-new-artist categories
  won        BOOLEAN NOT NULL
);
```

**Design rationale to discuss:**
- Billboard's `peak` and `weeks_on_chart` columns are **derived** from `ChartEntry`, so we don't store them. Show the functional dependency that makes them redundant.
- Artist credits like "Drake Featuring Rihanna" break first normal form (more than one value in one field). Splitting them into `SongArtist` is the textbook fix.
- `UNIQUE (week_date, rank)` is a nice example of a constraint beyond the primary key.

### Cleaning challenges
1. **Title normalisation:** "Yesterday - Remastered 2009", "Blinding Lights (Radio Edit)", "Don't" / "Dont", inconsistent capitalisation. Strip suffixes in brackets or after " - " with regex, then compare normalised titles.
2. **Splitting artist credits:** "Drake Featuring Rihanna", "Drake & Future", "Drake;Rihanna" (Spotify uses `;`), "Drake, Rihanna", "Silk Sonic (Bruno Mars & Anderson .Paak)". This needs a parsing rule set plus handling of acts with "&" in the name, such as "Simon & Garfunkel". Keep a list of protected names.
3. **Matching artists across sources:** "Beyoncé" / "Beyonce"; "The Weeknd" / "Weeknd"; "P!nk" / "Pink"; "Jay-Z" / "JAY-Z" / "Jay Z". Use Levenshtein or Jaccard on q-grams (lecture methods).
4. **Duplicates:** Spotify lists the same song several times (single, album, deluxe edition, compilation). Choose one canonical version, e.g. the most popular or the earliest release, and log the rule.
5. **Missing values and selection bias:** many Billboard songs (especially pre-1970s) have no Spotify match, so their audio features stay NULL. If you only analyse matched songs, older decades are under-represented. This is a clear case of the selection bias from the cleaning lecture.
6. **Inconsistent Grammy rows:** nominee and artist fields are sometimes swapped or empty, depending on the category.

### Indexes
```sql
CREATE INDEX idx_chart_week     ON ChartEntry(week_date);
CREATE INDEX idx_chart_rank     ON ChartEntry(rank);        -- "all #1s" queries
CREATE INDEX idx_artist_name    ON Artist(name_norm);
CREATE INDEX idx_songartist_art ON SongArtist(artist_id);   -- reverse lookup artist → songs
```
`ChartEntry` has about 330k rows, so `EXPLAIN ANALYZE` before and after an index shows a clear speed-up for the report.

### Sample queries
- Artists with the most #1 hits per decade (`GROUP BY` on artist and `EXTRACT(decade)`).
- Longest-charting songs ever (`COUNT(*)` per song), with peak = `MIN(rank)`.
- Average danceability and duration of top-10 hits per year (a trend query).
- Grammy-nominated songs that never charted (`NOT EXISTS` or an outer join).
- Did Grammy winners peak higher than other nominees in the same category? (Subquery or `CASE`.)
- Songs with the most featured artists (`HAVING COUNT(*) > 3`).

### Risks and notes
- Title and artist parsing will take the most time. Keep the scope down by, for example, only using charts from 1980 onward if early matching is poor.
- Check how much of Billboard the Spotify dataset covers early on. If it's low, switch to a larger Spotify dataset.

---

## Idea D: ScoutDB (football player scouting)

**Difficulty:** cleaning 🔴 medium (hardest matching) · schema 🟡 easy–medium · implementation 🟡 about 2–2.5 weeks part-time with Claude

### Concept
A scouting tool. Users can:
- search players by position, age, nationality, league, market value and game rating
- find "undervalued" players (high EA FC rating, low Transfermarkt value)
- compare clubs (squad value, average rating)
- see one player's market value over time

### Data sources
| Source | Where | Contents |
|---|---|---|
| Transfermarkt | Kaggle `davidcariboo/player-scores`, which syncs weekly from GitHub `dcaribou/transfermarkt-datasets` | About 32k players, clubs, competitions, about 79k transfers, market-value history, games and appearances |
| EA Sports FC 25 ratings | Kaggle `nyagami/ea-sports-fc-25-database-ratings-and-stats` | Name, club, league, nation, position, overall rating, pace, shooting, passing, etc. |
| *(optional)* FIFA multi-year ratings | Kaggle `stefanoleone992` FIFA/EA FC complete player datasets | Ratings across several seasons, if you want history |

### ER outline
- `League` 1 — N `Club` 1 — N `Player`, where `Player` stores the current club
- `Player` 1 — N `Valuation`, one row per date
- `Player` 1 — N `PlayerRating`, one row per game edition or season

### Schema (DDL)
```sql
CREATE TABLE League (
  league_id   SERIAL PRIMARY KEY,
  name        VARCHAR(80) NOT NULL UNIQUE,
  country     VARCHAR(60) NOT NULL
);

CREATE TABLE Club (
  club_id     SERIAL PRIMARY KEY,
  name        VARCHAR(100) NOT NULL,
  name_norm   VARCHAR(100) NOT NULL UNIQUE,
  league_id   INT REFERENCES League(league_id)
);

CREATE TABLE Player (
  player_id     SERIAL PRIMARY KEY,
  tm_id         INT UNIQUE,                       -- Transfermarkt id
  full_name     VARCHAR(120) NOT NULL,
  name_norm     VARCHAR(120) NOT NULL,
  birth_date    DATE,
  nationality   VARCHAR(60),
  position      VARCHAR(5) CHECK (position IN ('GK','DEF','MID','FWD')),
  foot          VARCHAR(5) CHECK (foot IN ('left','right','both')),
  height_cm     SMALLINT CHECK (height_cm BETWEEN 140 AND 220),
  club_id       INT REFERENCES Club(club_id) ON DELETE SET NULL
);

CREATE TABLE Valuation (
  player_id   INT REFERENCES Player(player_id) ON DELETE CASCADE,
  val_date    DATE NOT NULL,
  value_eur   BIGINT NOT NULL CHECK (value_eur >= 0),
  PRIMARY KEY (player_id, val_date)
);

CREATE TABLE PlayerRating (
  player_id   INT REFERENCES Player(player_id) ON DELETE CASCADE,
  edition     VARCHAR(10) NOT NULL,             -- e.g. 'FC25'
  overall     SMALLINT NOT NULL CHECK (overall BETWEEN 1 AND 99),
  pace        SMALLINT CHECK (pace BETWEEN 1 AND 99),
  shooting    SMALLINT CHECK (shooting BETWEEN 1 AND 99),
  passing     SMALLINT CHECK (passing BETWEEN 1 AND 99),
  dribbling   SMALLINT CHECK (dribbling BETWEEN 1 AND 99),
  defending   SMALLINT CHECK (defending BETWEEN 1 AND 99),
  physical    SMALLINT CHECK (physical BETWEEN 1 AND 99),
  PRIMARY KEY (player_id, edition)
);
```

**Design rationale to discuss:**
- The current club is stored on `Player`; the full transfer history is left out to keep the scope down, and could become a `Transfer` table later.
- The detailed positions in the sources (ST, LW, CDM, ...) are mapped to 4 broad groups, so the `CHECK` constraint stays simple.

### Cleaning challenges
1. **Matching players across sources (the hardest part):** "K. Mbappé" / "Kylian Mbappé Lottin"; "Vinícius Júnior" / "Vini Jr."; players with the same name. Block by birth date and nationality, then fuzzy-match names (Jaro-Winkler / Levenshtein on names without accents). Log the confidence for each match.
2. **Club names:** "Man Utd" / "Manchester United FC" / "Manchester United"; "Inter" / "FC Internazionale Milano"; "Bayern München" / "FC Bayern Munich". Use an alias table plus fuzzy matching.
3. **Conflicting values:** height, preferred foot or position differ between sources. Pick a rule for which source wins (an update-based repair) and count the conflicts.
4. **Missing values:** market value is missing for lower-league or retired players, and birth date or height is missing in some rows.
5. **Out-of-date data:** players who moved clubs. EA FC ratings are from a fixed snapshot, while Transfermarkt is current.

### Indexes
```sql
CREATE INDEX idx_player_position ON Player(position);
CREATE INDEX idx_player_club     ON Player(club_id);
CREATE INDEX idx_player_namenorm ON Player(name_norm);
CREATE INDEX idx_valuation_date  ON Valuation(val_date);
```

### Sample queries
- Undervalued players: overall ≥ 80 and latest value below the median for their position (a subquery picks the latest valuation).
- Total squad value and average rating per club, per league (`GROUP BY`, `HAVING`).
- Players whose value grew the most in the last 2 years (self-join on `Valuation`).
- Best under-21 player per position (window function, or `MAX` in a correlated subquery).
- Players with a rating but no Transfermarkt match (outer join): the matching gaps.

### Risks and notes
- Name matching is noticeably harder than in the other ideas, and has more false positives and false negatives. Expect more manual checking.
- Great "wow" factor at the demo, but the riskiest option if time is short.

---

## Side-by-side comparison

| | A: WhereToLive 🌍 | B: GameScope 🎮 | C: ChartTrack 🎵 | D: ScoutDB ⚽ |
|---|---|---|---|---|
| Tables | 4 | 5 | 5 | 5 |
| Sources | 3 (+ ISO list) | 3 | 3 | 2–3 |
| Biggest table | Measurement (~100k+) | Release (~60k+) | ChartEntry (~330k) | Valuation (~400k+) |
| Main cleaning challenge | Country-name → ISO3 mapping, KNN imputation | Title, platform and publisher matching | Title and artist parsing and matching, duplicate Spotify versions | Player and club name matching |
| Cleaning difficulty | 🟢 Easy | 🟡 Easy–medium | 🟡 Medium | 🔴 Medium (hardest) |
| Schema difficulty | 🟢 Easy | 🟢 Easy | 🟡 Easy–medium | 🟡 Easy–medium |
| Rough time (part-time, with Claude) | ~1–1.5 weeks | ~1.5–2 weeks | ~2 weeks | ~2–2.5 weeks |
| Demo appeal | Medium | High | High | High |
| Fit with lecture topics | Very high (KNN, inclusion dependencies, repairs) | Very high (matching records, missing values) | Very high (first normal form, matching, selection bias) | High (matching records, conflicting values) |
