# WhereToLive: project spec

**Status:** draft for review by both team members. The download script works; nothing else is built yet. See also the [design proposal](design.md).
**Last updated:** 2026-12-10

The numbers here come from a throwaway trial run on the downloaded files. The real pipeline must reproduce them, and its output replaces them if they differ.

## 1. What we are building

A web application for comparing countries by quality of life. The user decides what matters to them, and the system ranks countries on real data from several public sources. It also shows how the data was cleaned.

**Goals**
- Integrate several real sources into one well-designed relational database.
- Clean the data with the methods taught in the course, and be able to justify each choice with a number.
- Answer the user's questions with SQL that runs in the database.

**Not goals:** user accounts, live data updates, predictions, a polished interface.

## 2. Requirement checklist

| Requirement in the project PDF | Where we handle it |
|---|---|
| 1. Real-world data | Section 3 |
| 2. Data management challenge | Section 4: integration, entity resolution, inconsistency, missing values |
| 3. Database design and rationale | Section 5 |
| 4. Implementation, constraints, indexes | Sections 5 and 6 |
| 5. Meaningful SQL | Section 7 |
| 6. Simple application | Sections 7 and 8 |
| Report, up to 5 pages | [report.md](report.md), updated after each step |
| GitHub repository | This repository |
| Evaluation meeting | Section 9 lists likely questions |

## 3. Datasets

We use **6 datasets**. Three supply the values in the database, two help with names and regions, and one is only an answer key for checking our cleaning.

| # | Dataset | Role | Size | License |
|---|---|---|---|---|
| 1 | World Happiness Report history, 2005–2023 (Kaggle `jainaru/world-happiness-report-2024-yearly-updated`) | Values: happiness and 4 survey indicators | 2,363 rows, 165 country names | CC0 |
| 2 | WHO Life Expectancy, 2000–2015 (Kaggle `kumarajarshi/life-expectancy-who`) | Values: adult mortality, schooling | 2,938 rows, 193 countries | "Other"; no clear terms found |
| 3 | World Bank indicators (19 CSV files from the World Bank API) | Values: 19 indicators on economy, health, education, safety and living conditions | 266 rows per file, one column per year | To confirm before submission |
| 4 | ISO 3166 country list (GitHub `lukes/ISO-3166-Countries-with-Regional-Codes`) | Reference: codes, names, regions | 249 countries | To confirm before submission |
| 5 | Yearly happiness reports, 2015–2019 (Kaggle `unsdsn/world-happiness`) | Extra country-name spellings only | 5 files, 155–158 rows each | CC0 |
| 6 | Official WHO adult mortality and life expectancy (WHO GHO API, `WHOSIS_000004` and `WHOSIS_000001`) | Answer key only, never loaded | 4,440 country rows each, 2000–2023 | To confirm before submission |

Raw files stay out of git. Run `python etl/download.py` to fetch them. World Bank files are updated over time, so the script records the date and a checksum of every file in `data/raw/manifest.json`. If the counts in this spec stop matching, compare the manifests first.

### 3.1 Did we consider better datasets?

| Alternative | What we found | Decision |
|---|---|---|
| Official World Happiness Report 2026 file | Newer (to 2025), but it holds 3-year averages, has no 2013, and has explanatory columns only from 2019 | Keep dataset 1. It has single-year scores from 2005 and the raw survey answers |
| Our World in Data happiness series | 2011–2025, score only | Keep dataset 1 |
| Official WHO data (GHO) | Clean and goes to 2023 | Use as the answer key, see below |
| UNDP Human Development data | Clean, 1990–2023. The Kaggle "Schooling" column matches its *expected* years of schooling (correlation 0.94) | Not needed. It told us how to label the column correctly |

**Why keep the Kaggle WHO file when an official one exists?** Compared with the official data, 20% of its adult mortality values are off by more than half. That makes it a realistic dirty source. The official data then tells us whether our repairs are right, which most projects cannot measure. If the goal were only the best possible data, we would load the official file directly. We should say so openly if asked.

### 3.2 A trap we avoided

The yearly happiness reports (dataset 5) do not measure the same thing as the history file. Their score is an average of the three years *before* the report: the 2015 report matches our own 2012–2014 average to within 0.04 points. Mixing them with single-year scores would create false conflicts, so dataset 5 supplies names only.

### 3.3 Scope

- **Countries and territories: 217.** Every ISO entry, plus Kosovo, with at least one value in our sources. 164 of them have happiness scores. Cook Islands and Niue appear in the WHO file but have no usable values, so they are left out.
- **Years: 1990–2024.** Each indicator covers the years its source provides. 2025 is left out because it is incomplete.
- **Indicators: 26.**
- **Size: 130,725 values.** 120,066 are original, 463 repaired and 10,196 imputed.

The PDF asks for "enough data to demonstrate realistic usage" and gives no number. Our first version had 13 indicators and about 33,000 values. We doubled the indicators because the new ones matter when choosing where to live, and because a larger table gives indexes a real job.

| Group | Indicator | Dataset | Years | Better when |
|---|---|---|---|---|
| Wellbeing | Happiness score (0–10) | 1 | 2005–2023 | higher |
| Wellbeing | Social support | 1 | 2005–2023 | higher |
| Wellbeing | Freedom to make life choices | 1 | 2005–2023 | higher |
| Wellbeing | Generosity | 1 | 2005–2023 | higher |
| Wellbeing | Perceptions of corruption | 1 | 2005–2023 | lower |
| Economy | GDP per person (PPP, constant prices) | 3 | 1990–2024 | higher |
| Economy | Unemployment (%) | 3 | 1991–2024 | lower |
| Economy | Inflation (% per year) | 3 | 1990–2024 | lower |
| Economy | Income inequality (Gini) | 3 | 1990–2024 | lower |
| Health | Life expectancy | 3 | 1990–2024 | higher |
| Health | Infant mortality (per 1,000 births) | 3 | 1990–2024 | lower |
| Health | Health spending (% of GDP) | 3 | 2000–2024 | higher |
| Health | Physicians (per 1,000 people) | 3 | 1990–2023 | higher |
| Health | Adult mortality (per 1,000) | 2 | 2000–2015 | lower |
| Education | Expected years of schooling | 2 | 2000–2015 | higher |
| Education | Education spending (% of GDP) | 3 | 1990–2024 | higher |
| Education | Secondary enrolment (% gross) | 3 | 1990–2024 | higher |
| Education | Tertiary enrolment (% gross) | 3 | 1990–2024 | higher |
| Safety and equality | Homicides (per 100,000) | 3 | 1990–2023 | lower |
| Safety and equality | Women in parliament (%) | 3 | 1997–2024 | higher |
| Living conditions | Internet users (%) | 3 | 1990–2024 | higher |
| Living conditions | Access to electricity (%) | 3 | 1990–2024 | higher |
| Living conditions | Basic drinking water (%) | 3 | 2000–2024 | higher |
| Living conditions | Basic sanitation (%) | 3 | 2000–2024 | higher |
| Living conditions | Air pollution (PM2.5) | 3 | 1990–2023 | lower |
| Context | Population | 3 | 1990–2024 | not ranked |

"Lower inflation is better" is a simplification, because falling prices are also a problem. We say so in the application.

**WHO columns we leave out:** population (about 55% of comparable values are off by 5 times or more, e.g. China 2002 = 1,284), GDP and health spending (the World Bank covers GDP, and 1,303 "percentage" values exceed 100), BMI (1,820 of 2,938 rows have a national average below 12 or above 40), infant deaths (13 rows exceed 1,000), and the vaccination, disease, alcohol and thinness columns, which the application does not need.

## 4. Cleaning decisions

The steps run in this order. Each writes its counts to a log that feeds the report.

### 4.1 Entity resolution: country names

**Problem.** The happiness and WHO files contain 228 different spellings. "South Korea", "Republic of Korea" and "Korea, Republic of" are one country.

**Method.** Each step only sees the names the previous one could not resolve.

| Step | What it does | Names resolved |
|---|---|---|
| 1. Exact | Same text as the ISO name | 185 |
| 2. Normalise | Lowercase, remove accents and punctuation | 6 |
| 3. Sort words | "Republic of Korea" and "Korea, Republic of" become equal | 6 |
| 4. 3-gram Jaccard | Accept when similarity is at least 0.45 | 3 |
| 5. Manual alias list | Written by hand, reviewed by both of us | 24 |
| Excluded | Northern Cyprus and Somaliland, two spellings each, have no ISO code | 4 |

**Why 0.45?** The lowest correct match above it scores 0.46 ("United States"), and the highest wrong match scores 0.38 ("North Cyprus" → "Cyprus"). We picked the threshold after looking at these names, so it fits this data and is not a general rule.

**Why not edit distance alone?** It is dangerous for short names. "Iran" is one edit from "Iraq", and the closest name to "South Korea" is "South Africa". The lecture suggests Jaccard to prune and then Levenshtein to remove false positives. Here only three pairs pass the Jaccard step and all are correct, so Levenshtein has nothing to remove. We still compute it and log it.

**Why so many manual names?** Names such as "Ivory Coast" and "Laos" share almost no letters with the ISO name. No string method can find them; that takes knowledge.

**Stored in:** `CountryAlias`, with the method that resolved each name.

### 4.2 Inclusion dependency: rows that are not countries

**Problem.** `Measurement[iso3] ⊆ Country[iso3]` must hold. The World Bank files contain 50 groups such as "Arab World" and "High income".

**Decision.** Deletion-based repair. Groups are not countries, so there is nothing to correct.

**Exceptions.** Kosovo (`XKX`) is not in the ISO list but is a real entry in both sources, so we add it by hand. Taiwan has an ISO code but no region in the file. We assign Kosovo to Southern Europe and Taiwan to Eastern Asia.

**Reading trap.** Namibia's two-letter code is `NA`, which pandas reads as a missing value. We turn that behaviour off for the ISO file.

### 4.3 Functional dependency: sources that disagree

**Problem.** `country, year → life expectancy` should hold, but WHO (Kaggle) and the World Bank both report it. In 420 of 2,928 shared pairs they differ by more than 3 years.

**Decision.** The World Bank value wins and we do not load the Kaggle one.

**Why.** The official WHO data is closer to the World Bank (average difference 1.24 years) than to the Kaggle file (1.82 years). The World Bank also covers every year in scope.

### 4.4 Errors and outliers

**Problem.** Some adult mortality values in the WHO file have lost digits. Afghanistan reads 316, **3**, 295 over three years. Some schooling values are 0, which is impossible for a whole country. Türkiye's education spending in 1998 is also exactly 0, between normal values.

**Detection rules**
- Adult mortality: flag a value below one third of that country's median.
- Schooling and education spending: flag a value of exactly 0.

**Decision.** Update-based repair. A flagged value is treated as missing, then filled with the method in 4.5. The original value is kept beside the repaired one. If no close neighbour exists, we delete the value.

| Indicator | Flagged | Repaired | Left empty |
|---|---|---|---|
| Adult mortality | 479 | 448 | 31 |
| Schooling | 28 | 14 | 14 |
| Education spending | 1 | 1 | 0 |
| **Total** | **508** | **463** | **45** |

**Evidence.** We compared three adult mortality rules with the official WHO data:

| Rule | Flagged | Flagged values that were really wrong | Wrong values it found |
|---|---|---|---|
| Below a third of both neighbouring years | 229 | 100% | 40% |
| **Below a third of the country median (chosen)** | 479 | **100%** | **84%** |
| Under half or over double the median | 519 | 93% | 84% |

"Wrong" means more than 50% away from the official value. We chose the second rule because it never damaged a good value. On the 448 repaired values the average error falls from **179.1 to 30.8**.

**Known limit.** The rule misses 93 wrong values. We report this and do not fix them using the answer key, because that would make the check meaningless.

**An outlier is not always an error.** We do not apply the one-third rule to World Bank data, because it would erase real events:
- Rwanda's life expectancy of 12.2 in 1994 is the genocide.
- Inflation of 23,773% in the DR Congo in 1994 is hyperinflation.
- China's infant mortality fell below a third of its median because it really improved.

Zeros are also kept where they are possible, such as no women in parliament or no internet users in 1990. Enrolment above 100% is valid too, since the gross rate counts pupils outside the normal age.

### 4.5 Missing values: KNN imputation

**Method.** KNN as taught: find the nearest neighbours, average them, fill the gap.
- Neighbours are rows of the **same country**.
- Distance is the difference in years, which is Euclidean distance in one dimension.
- k = 3, and no neighbour may be more than 3 years away.
- With no neighbour in range, the value stays missing.
- Filled values are never used as neighbours for other gaps.

**Why these neighbours?** We hid 10% of known values and measured the average error of each method on the same hidden values:

| Method | Education spending (% of GDP) | Internet users (%) | Unemployment (%) |
|---|---|---|---|
| Overall mean | 1.47 | 28.7 | 4.48 |
| Region mean | 1.23 | 24.4 | 4.07 |
| KNN on GDP, life expectancy and year (k=5) | 1.18 | 5.0 | 3.28 |
| **KNN on the same country's nearest years (k=3)** | **0.35** | **1.9** | **0.55** |

Real gaps often last several years, so we repeated the test while hiding 3-year blocks. That harder error is in the table below.

**When we do not impute**
- **Happiness score.** It is the main thing users compare, so it is always a real survey result.
- **A survey indicator in a year without a survey.** We only fill a question missing from a survey that took place.
- **Inflation.** The method is unreliable here: its error is 74% of the error from simply using the mean. For every indicator we do impute, the figure is 42% or less.
- **Income inequality (Gini).** Imputing would create 2,382 values against 2,241 real ones. We do not let invented values outnumber real ones.
- **Years before an indicator's first year or after its last.**

**Result per indicator.** "Missing" counts all 217 countries over the indicator's own years. "Error" is the average error with 3-year blocks hidden.

| Indicator | Original | Repaired | Imputed | Missing | Error | Error of the mean |
|---|---|---|---|---|---|---|
| Happiness score | 2,359 | 0 | 0 | 1,764 | not imputed | |
| Social support | 2,346 | 0 | 12 | 1,765 | 0.037 | 0.092 |
| Freedom | 2,323 | 0 | 33 | 1,767 | 0.049 | 0.117 |
| Generosity | 2,282 | 0 | 68 | 1,773 | 0.057 | 0.141 |
| Corruption | 2,234 | 0 | 56 | 1,833 | 0.045 | 0.151 |
| GDP per person | 6,792 | 0 | 46 | 757 | 1,101 | 18,144 |
| Unemployment | 6,315 | 0 | 9 | 1,054 | 0.90 | 4.63 |
| Inflation | 6,024 | 0 | 0 | 1,571 | not imputed | |
| Income inequality | 2,241 | 0 | 0 | 5,354 | not imputed | |
| Life expectancy | 7,560 | 0 | 0 | 35 | no gaps in range | |
| Infant mortality | 6,860 | 0 | 0 | 735 | no gaps in range | |
| Health spending | 4,562 | 0 | 199 | 664 | 0.55 | 2.31 |
| Physicians | 3,876 | 0 | 2,351 | 1,151 | 0.12 | 1.31 |
| Adult mortality | 2,449 | 448 | 0 | 575 | 8.1 | 95.7 |
| Schooling | 2,747 | 14 | 25 | 686 | 0.28 | 2.51 |
| Education spending | 4,050 | 1 | 1,702 | 1,842 | 0.51 | 1.56 |
| Secondary enrolment | 4,395 | 0 | 1,533 | 1,667 | 3.2 | 24.4 |
| Tertiary enrolment | 3,854 | 0 | 1,472 | 2,269 | 2.6 | 24.7 |
| Homicides | 4,061 | 0 | 1,101 | 2,216 | 1.5 | 8.1 |
| Women in parliament | 5,075 | 0 | 232 | 769 | 2.2 | 9.5 |
| Internet users | 6,214 | 0 | 885 | 496 | 3.0 | 29.5 |
| Electricity | 6,712 | 0 | 326 | 557 | 0.89 | 23.2 |
| Drinking water | 5,209 | 0 | 63 | 153 | 0.50 | 14.5 |
| Sanitation | 5,166 | 0 | 83 | 176 | 0.67 | 24.1 |
| Air pollution | 6,800 | 0 | 0 | 578 | no gaps in range | |
| Population | 7,560 | 0 | 0 | 35 | no gaps in range | |
| **Total: 130,725** | **120,066** | **463** | **10,196** | | | |

"No gaps in range" means no missing value had a real one within 3 years. Physicians has the largest imputed share, at 38%.

### 4.6 Selection bias

If we kept only country-years with a happiness score and all 19 World Bank indicators, 2005–2020 would shrink from 3,469 rows to 546, and from 217 countries to 79. Those 79 are the countries with the best statistics, so any ranking would be misleading. So we do not drop them. In the application:
- imputed and repaired values are marked;
- a country missing a chosen indicator is listed as "not ranked" with the reason, so it never disappears silently.

## 5. Database design

### 5.1 ER diagram

```mermaid
erDiagram
    Region ||--o{ Country : contains
    Country ||--o{ CountryAlias : "is also called"
    Source ||--o{ Indicator : provides
    Country ||--o{ Measurement : has
    Indicator ||--o{ Measurement : "is measured by"

    Region { int region_id PK
             string name UK
             string continent }
    Country { char iso3 PK
              string name UK
              int region_id FK }
    CountryAlias { string alias PK
                   char iso3 FK
                   string match_method
                   numeric similarity }
    Source { int source_id PK
             string name UK
             string url
             string license }
    Indicator { int indicator_id PK
                string code UK
                string name
                string unit
                int source_id FK
                boolean higher_is_better
                numeric min_value
                numeric max_value }
    Measurement { char iso3 PK, FK
                  int indicator_id PK, FK
                  int year PK
                  numeric value
                  string status
                  numeric original_value }
```

### 5.2 From functional dependencies to tables

Start with one wide relation of everything we know about a measurement:

`R(iso3, country, region, continent, indicator, indicator_name, unit, higher_is_better, min_value, max_value, source, url, license, year, value, status, original_value)`

Dependencies that hold:
1. `iso3 → country, region` and `country → iso3`
2. `region → continent`
3. `indicator → indicator_name, unit, higher_is_better, min_value, max_value, source`
4. `source → url, license`
5. `iso3, indicator, year → value, status, original_value`

The key is `{iso3, indicator, year}`. Dependencies 1–4 have a left side that is not a key, so `R` is not in 3NF or BCNF. It would repeat a country's region in every row.

3NF synthesis gives one table per left side: `Country`, `Region`, `Indicator`, `Source` and `Measurement`. `Measurement` contains the key, so no extra table is needed. In each table every left side is a key, so the result is also in **BCNF**. We then add short numeric ids for regions, indicators and sources. `CountryAlias` is separate, with its own dependency `alias → iso3, match_method, similarity`.

### 5.3 Schema

```sql
CREATE TABLE Region (
  region_id  SERIAL PRIMARY KEY,
  name       VARCHAR(60) NOT NULL UNIQUE,
  continent  VARCHAR(20) NOT NULL
);

CREATE TABLE Country (
  iso3       CHAR(3) PRIMARY KEY,
  name       VARCHAR(100) NOT NULL UNIQUE,
  region_id  INT NOT NULL REFERENCES Region(region_id)
);

CREATE TABLE CountryAlias (
  alias         VARCHAR(100) PRIMARY KEY,
  iso3          CHAR(3) NOT NULL REFERENCES Country(iso3) ON DELETE CASCADE,
  match_method  VARCHAR(12) NOT NULL
                CHECK (match_method IN ('exact','normalised','sorted','jaccard','manual')),
  similarity    NUMERIC(3,2) CHECK (similarity BETWEEN 0 AND 1)
);

CREATE TABLE Source (
  source_id  SERIAL PRIMARY KEY,
  name       VARCHAR(100) NOT NULL UNIQUE,
  url        TEXT NOT NULL,
  license    VARCHAR(100)
);

CREATE TABLE Indicator (
  indicator_id      SERIAL PRIMARY KEY,
  code              VARCHAR(40) NOT NULL UNIQUE,
  name              VARCHAR(100) NOT NULL,
  unit              VARCHAR(40) NOT NULL,
  source_id         INT NOT NULL REFERENCES Source(source_id),
  higher_is_better  BOOLEAN,            -- NULL means it is not used for ranking
  min_value         NUMERIC NOT NULL,
  max_value         NUMERIC NOT NULL,
  CHECK (min_value < max_value)
);

CREATE TABLE Measurement (
  iso3            CHAR(3)  NOT NULL REFERENCES Country(iso3) ON DELETE CASCADE,
  indicator_id    INT      NOT NULL REFERENCES Indicator(indicator_id),
  year            SMALLINT NOT NULL CHECK (year BETWEEN 1990 AND 2024),
  value           NUMERIC  NOT NULL,
  status          VARCHAR(8) NOT NULL DEFAULT 'original'
                  CHECK (status IN ('original','repaired','imputed')),
  original_value  NUMERIC,
  PRIMARY KEY (iso3, indicator_id, year),
  CHECK ((status = 'repaired') = (original_value IS NOT NULL))
);
```

A value must also lie between its indicator's `min_value` and `max_value`. That rule spans two tables, so `CHECK` cannot express it. The lecture's answer for this case is a trigger, so we add one on `Measurement`.

```sql
CREATE FUNCTION check_value_range() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM Indicator i
                 WHERE i.indicator_id = NEW.indicator_id
                   AND NEW.value BETWEEN i.min_value AND i.max_value) THEN
    RAISE EXCEPTION 'value % is outside the valid range of indicator %',
      NEW.value, NEW.indicator_id USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER measurement_value_range
  BEFORE INSERT OR UPDATE ON Measurement
  FOR EACH ROW EXECUTE FUNCTION check_value_range();
```

### 5.4 Design choices to defend

- **One row per value, not one column per indicator.** A new indicator needs no schema change, a missing value is simply no row, and each value can carry its own status. The cost is that comparing indicators needs joins or grouping.
- **`source_id` sits in `Indicator`, not `Measurement`.** After cleaning, each indicator has exactly one source. Storing it with each value would depend on only part of the key and break 3NF.
- **`original_value` is kept** so that every repair can be seen and undone.
- **Delete rules.** Deleting a country removes its aliases and values. Deleting a region, source or indicator that is in use is refused.

## 6. Indexes

| Index | Helps |
|---|---|
| Primary key `(iso3, indicator_id, year)` | Trends and comparison: one country, a few indicators |
| `Measurement(indicator_id, year)` | Ranking: one indicator across all countries |

The primary key starts with `iso3`, so it is a poor fit for ranking. PostgreSQL 18 can still use it by skipping from country to country, but it reads about 20 times more pages for one indicator and year. In a test on the trial data, the second index cut that query from 1.79 to 0.05 ms and the full ranking from 13.7 to 5.0 ms.

We also tried an index on `Country(region_id)`. PostgreSQL ignored it, because the table has only 217 rows, so we do not create it. The full results are in the [design proposal](design.md#3-tested-before-building).

## 7. What the system gives the user

| Screen | The user does | The system returns | SQL it shows |
|---|---|---|---|
| **Rank** | Picks a preset or sets how much each indicator matters, plus a year and optionally a region | Countries ordered by score, the reason for each score, and a "not ranked" list | Joins, `GROUP BY`, `HAVING`, window function |
| **Compare** | Picks 2–4 countries and a year | Their values side by side, with the region average | Join, outer join for gaps |
| **Trends** | Picks a country and an indicator | A yearly line against the region average | Grouped subquery |
| **Similar countries** | Picks a country and a year | The 5 closest countries | Self-join, Euclidean distance |
| **Data quality** | Opens the page | Name matches, repairs with before and after, imputed counts, coverage | Aggregates, outer join |

### 7.1 How the ranking works

1. **Importance.** The user gives each indicator an importance from 0 (ignore) to 5. Presets fill these in, and the user can change them.
2. **Value.** For each country we take the latest value from the chosen year or the two years before it, and show which year it is from.
3. **Points.** Each value becomes 0–100 points: the percentage of ranked countries it is at least as good as. For indicators where lower is better, such as homicides, the order is reversed.
4. **Score.** The weighted average of the points: `sum(importance × points) / sum(importance)`.
5. **Order.** Highest score first. Points are always computed over all ranked countries, so choosing a region filters the list without changing anyone's score.

**Why percentile points?** Our first design scaled values between the minimum and maximum. On real data one extreme country squeezed the rest together. For homicides, the median country already got 97 points out of 100, so giving safety a high importance changed little. Percentiles spread countries evenly. The cost is that they ignore how large a gap is: first and second place may be nearly equal or far apart. We therefore always show the real values too.

In SQL the points are `CUME_DIST()` over each indicator. Unlike `PERCENT_RANK()`, it gives full points to every country tied at the best value, such as 100% electricity access.

### 7.2 What each result shows

- Rank, country, region and total score.
- Points per indicator, so the user sees why a country is high or low.
- The real value and its year.
- A mark on repaired and imputed values.
- Countries that cannot be ranked, with the indicators they lack.

The score is relative to the user's choices. It is not an official measure of quality of life, and the application says so.

### 7.3 Presets

| Preset | Indicators (importance) |
|---|---|
| Balanced | Happiness, freedom, GDP per person, life expectancy, homicides, unemployment (3 each) |
| Family | Homicides (5), infant mortality, secondary enrolment, physicians (4 each), air pollution (2) |
| Career | GDP per person (5), unemployment (4), inflation (3), internet users (2) |

Adult mortality and schooling stop at 2015, so they are offered only for years up to 2017. Population is shown but never ranked.

### 7.4 Countries without a happiness score

53 of the 217 countries and territories have no happiness score in any year. They hold about 0.7% of the population in our data, and 46 of them have fewer than 1 million people.

**Decision.** We do not estimate these scores. Happiness is one optional indicator. When it is chosen, only countries with a score are ranked, and the others are listed as "not ranked: no happiness survey".

**Evidence.** We hid each of 139 countries in turn and estimated its score with KNN (k=5) on GDP, life expectancy, unemployment and internet use, averaged over 2021–2023:

| Measure | Result |
|---|---|
| Average error, KNN | 0.55 points |
| Average error, overall mean | 0.97 points |
| Estimates off by more than 1 point | 16% |
| Median ranking error | 14 places |

A 14-place error is too large for a ranking. Only 16 of the 53 have all four inputs in 2022, so most could not be estimated anyway.

Scored countries are not surveyed every year: 138 have a score in 2023, and 143 have one between 2021 and 2023. This is why step 2 looks back two years.

### 7.5 Similar countries

Euclidean distance over standardised GDP, life expectancy, unemployment and internet use, so no unit dominates.

## 8. Technology

- **Database:** PostgreSQL 18.
- **Cleaning:** Python with pandas. Jaccard, Levenshtein and KNN are written by us so we can explain them.
- **Backend:** FastAPI with `psycopg` and handwritten, parameterised SQL. No ORM, so the SQL stays visible.
- **Frontend:** React and TypeScript with Vite.
- **Password:** read from a local `.env` file that git ignores.

## 9. Questions to prepare for

- Why does "Iran" not match "Iraq"?
- How do you know the repairs are correct?
- Why not use the official WHO file directly?
- Why are some values still missing, and why is Gini not imputed?
- Why did you keep a life expectancy of 12?
- Is the schema in BCNF, and why is `source_id` not in `Measurement`?
- Which index does the ranking query use?
- Why percentiles and not minimum–maximum scaling?
- Why not estimate happiness for the missing countries?

## 10. Work order

After each step we update [report.md](report.md) in the same commit.

| Step | Output | Report section |
|---|---|---|
| 1. Datasets and cleaning plan | This spec | Data sources, challenges (drafted) |
| 2. Schema | `sql/schema.sql`, trigger | Database design |
| 3. Cleaning pipeline | Download script, cleaning code, log, tests | Challenges: final numbers |
| 4. Load and index | Filled database, `EXPLAIN` results | Design: indexes |
| 5. Queries and backend | SQL files, API | Representative queries |
| 6. Frontend | The five screens | Application overview, screenshot |
| 7. Final pass | Report as a PDF of 5 pages or fewer, demo rehearsal | All |
