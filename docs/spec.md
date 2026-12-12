# WhereToLive: project spec

**Status:** draft for review by both team members. Downloading, cleaning, loading the database and the SQL queries work; the application is not built yet. See also the [design proposal](design.md).
**Last updated:** 2026-12-10

The cleaning numbers come from `python etl/clean.py` and `python etl/validate.py`. Comparisons with methods we did not choose, the life expectancy check in 4.3, the selection bias figures in 4.6, and the climate check in 4.7 come from earlier trial runs on the same files. The index timings come from `python sql/index_timing.py`.

## 1. What we are building

A web application that helps a user decide where to live. The user decides what matters to them, and the system ranks countries on real data from several public sources. It also covers monthly climate and the cost of living in almost 5,000 cities.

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

We use **9 datasets**. Five supply the values in the database, three help with names, regions and places, and one is only an answer key for checking our cleaning.

| # | Dataset and link | We use it for | Size | License |
|---|---|---|---|---|
| 1 | [World Happiness Report history](https://www.kaggle.com/datasets/jainaru/world-happiness-report-2024-yearly-updated), Kaggle | `CountryYear`: happiness and 3 survey answers | 2,363 rows, 2005–2023 | CC0 |
| 2 | [Life Expectancy (WHO)](https://www.kaggle.com/datasets/kumarajarshi/life-expectancy-who), Kaggle | `CountryYear`: adult mortality | 2,938 rows, 2000–2015 | "Other"; no clear terms found |
| 3 | [World Bank indicators](https://data.worldbank.org/), 11 files from the [API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) | `CountryYear`: 11 indicators, listed below | 266 rows per file, one column per year, 1960–2025 | [CC BY 4.0](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) |
| 4 | [ISO 3166 country list](https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes), GitHub | `Region`, `Country`: codes, names, regions | 249 rows | CC BY-SA 4.0 |
| 5 | [World Happiness Report 2015–2019](https://www.kaggle.com/datasets/unsdsn/world-happiness), Kaggle | Extra country-name spellings only | 5 files, 155–158 rows each | CC0 |
| 6 | [WHO Global Health Observatory](https://www.who.int/data/gho), official [API](https://www.who.int/data/gho/info/gho-odata-api) (`WHOSIS_000004`, `WHOSIS_000001`) | Answer key for our repairs, never loaded | 4,440 country rows each, 2000–2023 | [WHO terms](https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions) |
| 7 | [Climate Knowledge Portal](https://climateknowledgeportal.worldbank.org/), World Bank API, based on [CRU TS 4.10](https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.10/) | `Climate`: temperature, rain | 246 country codes, every month 1901–2025 | World Bank open data; CRU TS is under the Open Government Licence |
| 8 | [Global Cost of Living](https://www.kaggle.com/datasets/mvieira101/global-cost-of-living), Kaggle, file `cost-of-living_v2.csv` | `City`: 7 prices | 4,956 cities, 2022 | CC0 on Kaggle, but scraped from [Numbeo](https://www.numbeo.com) |
| 9 | [GeoNames](https://www.geonames.org/), places with 500 people or more (`cities500`) and state names, from the [download page](https://download.geonames.org/export/dump/) | `City`: one place per city, its coordinates, and the city a borough belongs to | 237,779 places | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

**The 11 World Bank indicators.** All are marked CC BY 4.0. The World Bank collects them from other organisations, named in the last column.

| Our field | Code and link | What it is | Original source |
|---|---|---|---|
| `gdp_per_person` | [NY.GDP.PCAP.PP.KD](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD) | GDP per person, PPP, constant 2021 dollars | International Comparison Program, World Bank |
| `unemployment` | [SL.UEM.TOTL.ZS](https://data.worldbank.org/indicator/SL.UEM.TOTL.ZS) | Unemployment, % of workforce | International Labour Organization |
| `inflation` | [FP.CPI.TOTL.ZG](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG) | Inflation, % per year | International Monetary Fund |
| `life_expectancy` | [SP.DYN.LE00.IN](https://data.worldbank.org/indicator/SP.DYN.LE00.IN) | Life expectancy at birth | UN World Population Prospects |
| `infant_mortality` | [SP.DYN.IMRT.IN](https://data.worldbank.org/indicator/SP.DYN.IMRT.IN) | Infant deaths per 1,000 births | UN child mortality group (UNICEF) |
| `physicians` | [SH.MED.PHYS.ZS](https://data.worldbank.org/indicator/SH.MED.PHYS.ZS) | Physicians per 1,000 people | World Health Organization, OECD |
| `secondary_enrolment` | [SE.SEC.ENRR](https://data.worldbank.org/indicator/SE.SEC.ENRR) | Secondary enrolment, % gross | UNESCO |
| `homicide_rate` | [VC.IHR.PSRC.P5](https://data.worldbank.org/indicator/VC.IHR.PSRC.P5) | Homicides per 100,000 people | UN Office on Drugs and Crime |
| `internet_users` | [IT.NET.USER.ZS](https://data.worldbank.org/indicator/IT.NET.USER.ZS) | Internet users, % of people | International Telecommunication Union |
| `air_pollution` | [EN.ATM.PM25.MC.M3](https://data.worldbank.org/indicator/EN.ATM.PM25.MC.M3) | PM2.5 air pollution | Global Burden of Disease Study 2023 |
| `population` | [SP.POP.TOTL](https://data.worldbank.org/indicator/SP.POP.TOTL) | Population | UN World Population Prospects |

**What the licenses ask of us**
- **World Bank, CRU TS, the ISO list and GeoNames:** name the source. The report does this in its data table.
- **WHO (6):** its terms allow use for public health purposes and do not allow changing the data without permission. We only compare our repairs with it, and we do not publish or load it.
- **Still unclear:** the Kaggle WHO file (2) has no clear license, and the city prices (8) come from Numbeo even though Kaggle marks them CC0. We name both sources and keep the raw files out of git. The cleaned tables in `data/clean/`, which hold values derived from them, are in the repository so that the database can be rebuilt exactly.

Raw files stay out of git. Run `python etl/download.py` to fetch them. World Bank and GeoNames files are updated over time, so the script records the date and a checksum of every file in `data/raw/manifest.json`. If the counts in this spec stop matching, compare the manifests first.

The clean data is in git (`data/clean/`), so the numbers in this spec and the report stay reproducible: `python etl/load.py` builds the same database without downloading anything. After running `clean.py` on fresh downloads, `git status` shows whether any clean file changed.

### 3.1 Did we consider better datasets?

| Alternative | What we found | Decision |
|---|---|---|
| Official World Happiness Report 2026 file | Newer (to 2025), but it holds 3-year averages, has no 2013, and has explanatory columns only from 2019 | Keep dataset 1. It has single-year scores from 2005 and the raw survey answers |
| Our World in Data happiness series | 2011–2025, score only | Keep dataset 1 |
| Visa rules between countries (Passport Index, 39,601 pairs) | Nearly clean, but it covers visits and not the right to live somewhere | Left out, to keep the design at 5 tables |
| UN migration between countries (72,736 rows for our countries) | Not needed for the application | Left out |
| Our World in Data monthly temperature | 187 of our countries, no rain | Used once to check dataset 7, see 4.7 |
| Official WHO data (GHO) | Clean and goes to 2023 | Use as the answer key, see below |

**Why keep the Kaggle WHO file when an official one exists?** Compared with the official data, 20% of its adult mortality values are off by more than half. That makes it a realistic dirty source. The official data then tells us whether our repairs are right, which most projects cannot measure. If the goal were only the best possible data, we would load the official file directly. We should say so openly if asked.

### 3.2 A trap we avoided

The yearly happiness reports (dataset 5) do not measure the same thing as the history file. Their score is an average of the three years *before* the report: the 2015 report matches our own 2012–2014 average to within 0.04 points. Mixing them with single-year scores would create false conflicts, so dataset 5 supplies names only.

### 3.3 Scope

- **Countries and territories: 217.** Every ISO entry, plus Kosovo, with at least one value in our sources. 164 of them have happiness scores. Cook Islands and Niue appear in the WHO file but have no usable values, so they are left out.
- **Years: 1990–2024.** Each indicator covers the years its source provides. 2025 is left out because it is incomplete.
- **Yearly indicators: 16.** We had 26 and removed the 10 that were weakest or least useful: generosity, Gini, health spending, clean water, sanitation, schooling, education spending, tertiary enrolment, women in parliament and electricity.
- **Cities: 4,840** in 205 countries, with prices from 2022. 4,802 of them have a GeoNames place.
- **Size: 103,790 rows in 5 tables, holding 294,856 values.** 288,061 values are original, 450 repaired and 6,345 imputed.

| Table | Rows |
|---|---|
| `Region` | 17 |
| `Country` | 217 |
| `CountryYear` | 7,576 |
| `Climate` | 91,140 (217 countries × 35 years × 12 months) |
| `City` | 4,840 |
| **Total** | **103,790** |

The PDF asks for "enough data to demonstrate realistic usage" and gives no number. `Climate` holds 88% of the rows and is fairly clean. `CountryYear` and `City` hold the real cleaning work.

**Yearly indicators**

| Group | Indicator | Dataset | Years | Better when |
|---|---|---|---|---|
| Wellbeing | Happiness score (0–10) | 1 | 2005–2023 | higher |
| Wellbeing | Social support | 1 | 2005–2023 | higher |
| Wellbeing | Freedom to make life choices | 1 | 2005–2023 | higher |
| Wellbeing | Perceptions of corruption | 1 | 2005–2023 | lower |
| Economy | GDP per person (PPP, constant prices) | 3 | 1990–2024 | higher |
| Economy | Unemployment (%) | 3 | 1991–2024 | lower |
| Economy | Inflation (% per year) | 3 | 1990–2024 | lower |
| Health | Life expectancy | 3 | 1990–2024 | higher |
| Health | Infant mortality (per 1,000 births) | 3 | 1990–2024 | lower |
| Health | Physicians (per 1,000 people) | 3 | 1990–2023 | higher |
| Health | Adult mortality (per 1,000) | 2 | 2000–2015 | lower |
| Education | Secondary enrolment (% gross) | 3 | 1990–2024 | higher |
| Safety | Homicides (per 100,000) | 3 | 1990–2023 | lower |
| Living conditions | Internet users (%) | 3 | 1990–2024 | higher |
| Living conditions | Air pollution (PM2.5) | 3 | 1990–2023 | lower |
| Context | Population | 3 | 1990–2024 | not ranked |

**City prices**, all in US dollars: rent of a 1-bedroom apartment in the centre and outside it, average monthly salary after tax, a cheap restaurant meal, a one-way transport ticket, monthly utilities and monthly internet. The source has 54 prices and a mortgage rate. We keep the 7 that say most about the cost of living.

"Lower inflation is better" is a simplification, because falling prices are also a problem. We say so in the application.

**WHO columns we leave out:** schooling (stops in 2015), population (about 55% of comparable values are off by 5 times or more, e.g. China 2002 = 1,284), GDP and health spending (the World Bank covers GDP, and 1,303 "percentage" values exceed 100), BMI (1,820 of 2,938 rows have a national average below 12 or above 40), infant deaths (13 rows exceed 1,000), and the vaccination, disease, alcohol and thinness columns, which the application does not need.

## 4. Cleaning decisions

[cleaning_rules.md](cleaning_rules.md) lists every rule in short form with its ID in the code. This section gives the evidence behind them. It starts with the plan: what each dataset needs and in which order we do it. Sections 4.1 to 4.7 then explain each decision with its evidence.

### 4.0 Cleaning plan

**What each dataset needs**

| Dataset | Problems found | What we do | Rows before → after |
|---|---|---|---|
| 1. Happiness history | Not UTF-8, country names only, 4 Somaliland rows, a few missing answers | Read as Latin-1, match names, remove Somaliland, fill 101 answers | 2,363 → 2,359 |
| 2. WHO (Kaggle) | Country names only, spaces in column names, 479 values with lost digits, unreliable columns | Keep only adult mortality, match names, repair 448 values, empty 31 | 2,928 with a value → 2,897 |
| 3. World Bank | One column per year, 4 header lines, 49 groups such as "Arab World", gaps, two wrong values | Turn years into rows, remove groups, keep 1990–2024, fill 5,925 gaps, repair 2 values | 7,560 country-years → 7,560 |
| 4. ISO list | Kosovo missing, Taiwan without a region, Namibia's code `NA` read as missing | Add Kosovo, set Taiwan's region, turn off the `NA` rule | 249 → 217 countries with data |
| 5. Happiness 2015–2019 | A different column name for the country in some years | Read names only | not loaded |
| 6. Official WHO | None | Compare with our repairs | not loaded |
| 7. Climate | Nested JSON, Kosovo as `KSV`, 29 places outside our countries | Turn into rows, change the code, remove the 29, keep 1990–2024 | 91,140 → 91,140 for our countries |
| 8. City prices | Country names only, "Congo" for both Congos, one town twice under two names, "nan" text, 5 impossible prices, gaps, marks in 16 city names | Match names, give each city a GeoNames place, move 4 cities to their real country, merge the town, empty 5 prices, fill 319 rents, fix names, remove cities with no price | 4,956 → 4,840 |
| 9. GeoNames | No header, quotes inside names, Namibia's code `NA`, places with the same name | Read without quoting and without the `NA` rule, prefer towns over districts | not loaded as a table |

**The steps, in order.** The order matters. Names come first because everything else needs the country code, and errors come before gaps so that a wrong value is never used to fill another.

| Step | File | What it does | Lecture topic | How we know it worked |
|---|---|---|---|---|
| 1. Read | `sources.py` | Reads each raw file into rows with the same shape | Data integration | Row counts match the table above |
| 2. Names | `names.py`, `similarity.py`, `aliases.csv` | Gives every row an ISO code | Entity resolution | 260 names: 198 + 16 + 7 + 31 + 4 matched, 4 excluded |
| 2b. Places | `places.py`, `city_places.csv`, `city_parts.csv` | Gives every city a GeoNames place, merges one place listed twice, moves cities to their real country, marks boroughs | Entity resolution | 4,905 of 4,945 cities placed, 1 merged, 4 moved, 13 boroughs |
| 3. Consistency | `consistency.py` | Removes rows that are not our countries, and keeps one source per value | Inclusion and functional dependencies, deletion repair | Every code exists in `Country`, and no key appears twice |
| 4. Errors | `errors.py` | Finds wrong values and empties them | Outliers, update repair | 486 flagged |
| 5. Gaps | `impute.py` | Fills gaps and emptied values where this is accurate enough | Missing values, KNN | 450 repaired and 6,345 filled |
| 6. Write | `clean.py` | Runs steps 1–5 and writes one CSV per table, plus the logs | | 103,790 rows and 294,856 values |
| 7. Check | `validate.py` | Compares the repairs with the official WHO data | | Average error falls from 179.1 to 30.6 |

**The output**, in `data/clean/`:

| File | Content |
|---|---|
| `region.csv`, `country.csv`, `country_year.csv`, `climate.csv`, `city.csv` | One file per table, ready to load |
| `name_matches.csv` | Every name, its code and the step that matched it |
| `city_matches.csv` | Every city, its GeoNames place, how it was found, and the other places with the same name |
| `changes.csv` | Every value we repaired, filled or removed, with the original, and every moved or merged city |
| `summary.json` | All counts, used by the report |

**Tests.** Each cleaning function gets a small test with a case from the real data: "Iran" must not match "Iraq", "Falkland Islands" must not match "Åland Islands", the 3 in 316, **3**, 295 must be flagged, Rwanda's 12.2 must be kept, a free bus ticket must be kept, and a gap with no year within 3 years must stay empty. More tests run the whole pipeline on the real data. They check the counts above, the primary and foreign keys, and a few known values. They all pass.

**How to run it**

```
pip install -r requirements.txt
python etl/download.py
python etl/clean.py
python etl/validate.py
python etl/load.py
python -m pytest
```

`clean.py` prints a fingerprint of the clean data, currently `0e1d03978e35`, so two computers can check that they have the same tables. `load.py` creates the tables and loads them in one transaction: if a row breaks a constraint, the database stays as it was.

Cleaning takes about 4 seconds. If a source changes, or a new country name appears, the pipeline stops and says what to fix instead of dropping rows silently.

### 4.1 Entity resolution: country names

**Problem.** The happiness, WHO and city files contain 260 different spellings with data we use. "South Korea", "Republic of Korea" and "Korea, Republic of" are one country.

**Method.** Each step only sees the names the previous one could not resolve.

| Step | What it does | Names resolved |
|---|---|---|
| 1. Exact | Same text as the ISO name | 198 |
| 2. Normalise | Lowercase, remove accents and punctuation | 16 |
| 3. Sort words | "Republic of Korea" and "Korea, Republic of" become equal | 7 |
| 4. Manual alias list | Written by hand, reviewed by both of us | 31 |
| 5. 3-gram Jaccard | Accept when similarity is at least 0.45 | 4 |
| Excluded | Northern Cyprus and Somaliland, two spellings each, have no ISO code | 4 |

**Why does the alias list come before Jaccard?** Because Jaccard makes a real mistake here. It matches "Falkland Islands" to "Åland Islands" with similarity 0.62, higher than the correct match "United States" → "United States of America" at 0.50. No threshold can separate the two, so known exceptions must be handled first. Every Jaccard match is also listed for a person to check. (Both island groups are outside our 217 countries, so this mistake would not have changed the final data. The next one might.)

**Why not edit distance alone?** It is dangerous for short names. "Iran" is one edit from "Iraq", and the closest name to "South Korea" is "South Africa". The lecture suggests Jaccard to prune and then Levenshtein to remove false positives. That does not help with the Falklands either: they are 3 edits from "Aland Islands", while "United States" is 11 edits from its correct name.

**Why so many manual names?** Names such as "Ivory Coast" and "Laos" share almost no letters with the ISO name. No string method can find them; that takes knowledge.

**Cities out of scope.** 11 cities belong to places that are not among our 217 countries, such as Jersey and Martinique. They are left out.

**City names.** The source writes some names with a stray mark, such as "`Ajman". We remove it. 87 rows share their city name with a city in another country, so a city is identified by name and country together. A name says nothing about which place it is, so every city also gets a GeoNames place; see 4.8.

**Recorded in:** `data/clean/name_matches.csv`, with the method that resolved each name.

### 4.2 Inclusion dependency: rows that are not countries

**Problem.** Every `iso3` in the data tables must exist in `Country`, for example `CountryYear[iso3] ⊆ Country[iso3]`. The World Bank files contain 49 groups with data, such as "Arab World" and "High income". The climate file has 29 codes for places outside our 217 countries.

**Decision.** Deletion-based repair. Groups are not countries, so there is nothing to correct.

**Exceptions.** Kosovo (`XKX`) is not in the ISO list but is a real entry in both sources, so we add it by hand. Taiwan has an ISO code but no region in the file. We assign Kosovo to Southern Europe and Taiwan to Eastern Asia. The climate file calls Kosovo `KSV`, so we change it to `XKX`.

**Reading trap.** Namibia's two-letter code is `NA`, which pandas reads as a missing value. We turn that behaviour off for the ISO file.

### 4.3 Functional dependency: sources that disagree

**Problem.** `country, year → life expectancy` should hold, but WHO (Kaggle) and the World Bank both report it. In 420 of 2,928 shared pairs they differ by more than 3 years.

**Decision.** The World Bank value wins and we do not load the Kaggle one.

**Why.** The official WHO data is closer to the World Bank (average difference 1.24 years) than to the Kaggle file (1.82 years). The World Bank also covers every year in scope.

### 4.4 Errors and outliers

**Problem.** Some adult mortality values in the WHO file have lost digits. Afghanistan reads 316, **3**, 295 over three years. Some city prices are impossible, such as internet for **$485,992** a month in Honiara.

**Detection rules**
- Adult mortality: flag a value below one third of that country's median.
- Physicians: two values flagged by hand. Italy 2002 reads 9.34, between 3.49 and 3.60. Antigua and Barbuda 1993 reads 3.03, between 0.92 and 0.76. We have no reference data for them, so this is our judgement. Guatemala 1990 also jumps, to 0.78 between 0.26 and 0.25, but we keep it because its later values are near 0.9.
- City prices above 0: flag a value more than 10 times above or below the country's median price. If the country has fewer than 5 cities with that price, flag it when it is more than 20 times above, or 50 times below, the world median.

**Decision.** Update-based repair. A flagged value is treated as missing, then filled with the method in 4.5. The original value is recorded in `data/clean/changes.csv`. If it cannot be filled reliably, we delete the value.

| Field | Flagged | Repaired | Left empty |
|---|---|---|---|
| Adult mortality | 479 | 448 | 31 |
| Physicians | 2 | 2 | 0 |
| City prices | 5 | 0 | 5 |
| **Total** | **486** | **450** | **36** |

The five city prices are:

| City | Price | Reported | Typical |
|---|---|---|---|
| Honiara, Solomon Islands | Internet | $485,992 | $34 (world) |
| Kermanshah, Iran | Rent in the centre | $12,609 | $356 (country) |
| Kermanshah, Iran | Rent outside | $8,989 | $246 (country) |
| Varadero, Cuba | Salary | $1,000 | $30 (country) |
| Bamenda, Cameroon | Transport ticket | $6.43 | $0.40 (country) |

We cannot check these five against another source.

**Enough reports.** We never flag a city that the source marks as having enough contributors. This keeps internet in Kabul at $716, which is 21 times the world median. Other Afghan cities also report high prices ($113 and $226), so it may well be real.

**Why 10 times?** A limit of 7 would remove 7 more prices, some of which may be real. A limit of 15 would miss one that looks wrong.

**Evidence.** We compared three adult mortality rules with the official WHO data:

| Rule | Flagged | Flagged values that were really wrong | Wrong values it found |
|---|---|---|---|
| Below a third of both neighbouring years | 229 | 100% | 40% |
| **Below a third of the country median (chosen)** | 479 | **100%** | **84%** |
| Under half or over double the median | 519 | 93% | 84% |

"Wrong" means more than 50% away from the official value. We chose the second rule because it never damaged a good value. On the 448 repaired values the average error falls from **179.1 to 30.6**.

**Known limit.** The rule misses 93 wrong values. We report this and do not fix them using the answer key, because that would make the check meaningless.

**An outlier is not always an error.** We do not apply the one-third rule to World Bank data, because it would erase real events:
- Rwanda's life expectancy of 12.2 in 1994 is the genocide.
- Inflation of 23,773% in the DR Congo in 1994 is hyperinflation.
- China's infant mortality fell below a third of its median because it really improved.
- Rent in central Mumbai is 5 times the Indian median. This is why the city rule uses 10 times and not 5.
- 46 cities have a transport ticket of $0. We keep them, because some places, such as Luxembourg, have free public transport.

Zeros are also kept where they are possible, such as no internet users in 1990. Enrolment above 100% is valid too, since the gross rate counts pupils outside the normal age.

### 4.5 Missing values: KNN imputation

**Method for yearly values.** KNN as taught: find the nearest neighbours, average them, fill the gap.
- Neighbours are rows of the **same country**.
- Distance is the difference in years, which is Euclidean distance in one dimension.
- k = 3, and no neighbour may be more than 3 years away.
- When all neighbours in range lie on one side of the gap, as after a country's last real value, only the nearest is used (k = 1). See *Past the end of a series* below.
- With no neighbour in range, the value stays missing.
- Filled values are never used as neighbours for other gaps.

**Why these neighbours?** In the trial we hid 10% of known values and measured the average error of each method on the same hidden values:

| Method | Internet users (%) | Unemployment (%) |
|---|---|---|
| Overall mean | 28.7 | 4.48 |
| Region mean | 24.4 | 4.07 |
| KNN on GDP, life expectancy and year (k=5) | 5.0 | 3.28 |
| **KNN on the same country's nearest years (k=3)** | **1.9** | **0.55** |

Real gaps often last several years, so we repeated the test while hiding 3-year blocks. That harder error is in the table below.

**Past the end of a series.** 1,702 of the 6,026 yearly fills lie before a country's first real value or after its last, mostly in recent years that the sources have not published yet. There the 3 nearest years all lie on one side and further back in time, so their average pulls the estimate into the past. We hid each country's first and last real value and estimated it from the years 1 to 3 before or after it:

| Indicator | Average of 3 years | Nearest year (chosen) | Overall mean |
|---|---|---|---|
| Internet users (%) | 3.47 | **2.73** | 39.3 |
| GDP per person | 1,762 | **1,470** | 18,625 |
| Unemployment (%) | 1.09 | **0.89** | 4.75 |
| Secondary enrolment (%) | 4.25 | **3.76** | 26.5 |
| Homicides | 2.50 | **2.38** | 7.85 |
| Physicians | 0.195 | **0.177** | 1.41 |

The nearest year is more accurate for 7 of the 9 indicators we fill, and at most 0.001 worse for the other two, freedom and social support. Dropping these fills instead would cut the countries that the Balanced preset can rank in 2023 from 101 to 65. `validate.py` repeats this check as `series_ends`.

**When we do not impute**
- **Happiness score.** It is the main thing users compare, so it is always a real survey result.
- **A survey indicator in a year without a survey.** We only fill a question missing from a survey that took place.
- **Inflation.** The method is unreliable here: its error is 74% of the error from simply using the mean. For every indicator we do impute, the figure is 47% or less.
- **Years before an indicator's first year or after its last.**

**Result per indicator.** "Missing" counts all 217 countries over the indicator's own years. "Error" is the average error with 3-year blocks hidden.

| Indicator | Original | Repaired | Imputed | Missing | Error | Error of the mean |
|---|---|---|---|---|---|---|
| Happiness score | 2,359 | 0 | 0 | 1,764 | not imputed | |
| Social support | 2,346 | 0 | 12 | 1,765 | 0.035 | 0.101 |
| Freedom | 2,323 | 0 | 33 | 1,767 | 0.050 | 0.107 |
| Corruption | 2,234 | 0 | 56 | 1,833 | 0.048 | 0.128 |
| GDP per person | 6,792 | 0 | 46 | 757 | 942 | 17,714 |
| Unemployment | 6,315 | 0 | 9 | 1,054 | 0.86 | 5.0 |
| Inflation | 6,024 | 0 | 0 | 1,571 | not imputed | |
| Life expectancy | 7,560 | 0 | 0 | 35 | no gaps in range | |
| Infant mortality | 6,860 | 0 | 0 | 735 | no gaps in range | |
| Physicians | 3,874 | 2 | 2,351 | 1,151 | 0.119 | 1.33 |
| Adult mortality | 2,449 | 448 | 0 | 575 | 8.5 | 93.7 |
| Secondary enrolment | 4,395 | 0 | 1,533 | 1,667 | 3.0 | 25.5 |
| Homicides | 4,061 | 0 | 1,101 | 2,216 | 1.31 | 7.5 |
| Internet users | 6,214 | 0 | 885 | 496 | 2.82 | 28.0 |
| Air pollution | 6,800 | 0 | 0 | 578 | no gaps in range | |
| Population | 7,560 | 0 | 0 | 35 | no gaps in range | |
| **Total: 84,642** | **78,166** | **450** | **6,026** | | | |

"No gaps in range" means no missing value had a real one within 3 years. Physicians has the largest imputed share, at 38%.

**Method for city rents.** Cities have no earlier years to use, so the neighbours are the 5 closest cities of the **same country**. Distance is Euclidean over the other prices, after a log transform and standardising. At least 3 shared prices and 3 neighbours are required.

We hid 300 known rents at a time, five times over, and measured the errors:

| Rent | KNN | Country median | Overall mean |
|---|---|---|---|
| In the centre | **$141** (18% off) | $207 (26% off) | $460 |
| Outside the centre | **$111** (18% off) | $165 (26% off) | $390 |

"% off" is the median error relative to the true rent.

**When we do not impute a city price.** The rule is: fill a rent only when the city's *other* rent is known. This fills 319 of the 344 rents where that applies.
- **Both rents and the salary are missing.** We hid all three together. KNN was then about 25% off for rent, no better than the country median. Filling such gaps would have added about 2,700 values, but not accurate ones.
- **Salary and the other prices.** KNN was about the same as the country median or worse, so we leave them empty.

| City price | Rows with a value |
|---|---|
| Internet | 95% |
| Meal | 93% |
| Utilities | 92% |
| Rent in the centre, rent outside | 77% each |
| Salary | 73% |
| Transport ticket | 71% |

**Empty cities.** After merging the town listed twice (4.8), 104 of the 4,944 cities in scope have none of the 7 prices. A row without data tells the user nothing, so we delete them. 4,840 remain.

**Reliability.** The source marks 922 of these cities as having enough contributors. We keep that mark as `enough_data` and show it to the user.

### 4.6 Selection bias

If we kept only country-years with a happiness score and all 11 World Bank indicators, 2005–2020 would shrink from 3,469 rows to 957, and from 217 countries to 121. Those 121 are the countries with the best statistics, so any ranking would be misleading. So we do not drop incomplete rows. In the application:
- it says that about 7% of the yearly values are estimates, and the report gives the total;
- a country missing a chosen indicator is listed as "not ranked" with the reason, so it never disappears silently.

City prices are biased too. They come from volunteers, so places with more contributors are better covered.

### 4.7 Climate: checks

The climate file has no gaps for our 217 countries, so we impute nothing. We compared its temperatures with a second source, Our World in Data, on 78,540 shared months:
- The typical difference is 0.5 °C, and the correlation is 0.996.
- 930 months (1.2%) differ by more than 3 °C. Most are in mountain countries such as Tajikistan, Andorra and Kyrgyzstan, probably because the two sources average high ground differently. We keep our source, which also has rain.

**Known limits.** A value is the average over a whole country, so it says little about large countries such as the United States. In 404 of the 91,140 months, both values repeat the same month of the year before exactly. This happens most in small island countries and suggests missing measurements in the original data.

### 4.8 Entity resolution: cities

**Problem.** The city file has only a name and a country. A key on `(iso3, name)` stops the same name twice in one country, but a key only compares text. It cannot see:
- one place under two names: "Ixtapa Zihuatanejo" and "Zihuatanejo" are one town, and "NYC" would not match "New York City";
- one name for several places: "Manhattan" is a borough of New York and a town in Kansas;
- a part listed next to its city: New York, and also Brooklyn, Queens, Bronx and Staten Island.

**Method.** GeoNames (dataset 9) does for cities what the ISO list does for countries. Each place has an id, its other names, its state, coordinates and population. `places.py` gives every city one place:

| Step | What it does | Cities |
|---|---|---|
| Main name | Same country, same name after normalising | 4,656 |
| Other name | Same country, one of the place's other names | 214 |
| By hand | `city_places.csv`, checked by a person | 31 |
| Other country | Found in the other Congo, or on the other half of Saint Martin | 4 |
| Not found | No place fits | 40 |

When several places fit, a town beats a district of a bigger place, and then the larger place wins. Without the first part, "Salamanca" became a district of Madrid, "Williamsburg" a part of Brooklyn and "Hollywood" a part of Los Angeles. 291 names fit two places of 10,000 people or more, such as Portland in Oregon and in Maine; `city_matches.csv` lists each with the other places, for checking.

**Why a list by hand?** Manhattan's prices are those of a small town (rent $800, against $3,852 in New York), so it is Manhattan in Kansas. For misspellings we tried edit distance: it proposed 23 matches, and 5 were wrong, such as Gwacheon → Hwacheon and Plainsboro → Swainsboro. As with country names, similarity only suggests; a person decided each of the other 30.

**What it found**
- **One place twice.** "Ixtapa Zihuatanejo" and "Zihuatanejo" are the same GeoNames place. We keep the row with more prices (7 against 5) and delete the other. `City.geonames_id` is `UNIQUE`, so the database refuses a second row for any place.
- **Cities in the wrong country.** The file writes both Congos as "Congo", and both halves of Saint Martin as "Sint Maarten". Our country matching read these as the Republic of the Congo and Sint Maarten, so Kinshasa, Lubumbashi and Goma, which are in DR Congo, and Marigot, on the French side, had the wrong country. GeoNames cannot find them there, so we look in the other country. Only a second source could show this. Moving them also changed one fill: Pointe-Noire's rent outside the centre had been estimated from Kinshasa and Goma, and now stays empty.
- **Boroughs.** 13 cities are a borough or district of another city in the data, from `city_parts.csv`: New York's four boroughs, Westminster in London, Shinjuku and Setagaya in Tokyo, a district of Moscow, Half Way Tree in Kingston, and Soweto, Sandton, Randburg and Roodepoort in Johannesburg. `City.part_of` points to the whole city.

**Why not find boroughs automatically?** Within 25 km of a city of 2 million people or more, in the same state, there are 130 smaller cities. Most are separate cities, such as Jersey City, Burbank or the suburbs of Paris, and GeoNames codes some independent cities, such as Beverly Hills, as districts. So we mark only the clear cases, and other overlaps may remain.

**Known limits.** The source has no state, so for the 291 ambiguous names we cannot prove which place it meant. Most are clear, but a few may be wrong. 40 cities keep no place.

## 5. Database design

The design follows the lecturer's sample project: five tables, and each one is a real thing with named columns.

### 5.1 ER diagram

```mermaid
erDiagram
    Region ||--o{ Country : contains
    Country ||--o{ CountryYear : "has, per year"
    Country ||--o{ Climate : "has, per month"
    Country ||--o{ City : contains
    City |o--o{ City : "has boroughs"

    Region { int region_id PK
             string name UK
             string continent }
    Country { char iso3 PK
              string name UK
              int region_id FK }
    CountryYear { char iso3 PK, FK
                  int year PK
                  numeric happiness
                  numeric social_support
                  numeric freedom
                  numeric corruption
                  bigint population
                  numeric gdp_per_person
                  numeric unemployment
                  numeric inflation
                  numeric life_expectancy
                  numeric infant_mortality
                  numeric adult_mortality
                  numeric physicians
                  numeric air_pollution
                  numeric secondary_enrolment
                  numeric homicide_rate
                  numeric internet_users }
    Climate { char iso3 PK, FK
              int year PK
              int month PK
              numeric temperature
              numeric rainfall }
    City { int city_id PK
           string name
           char iso3 FK
           int geonames_id UK
           numeric latitude
           numeric longitude
           int part_of FK
           numeric rent_center
           numeric rent_outside
           numeric salary
           numeric meal
           numeric transport_ticket
           numeric utilities
           numeric internet
           boolean enough_data }
```

The report version will use the lecture's notation, with `CountryYear` and `Climate` drawn as weak entities.

### 5.2 Keys

| Table | Primary key | Foreign key | Other key |
|---|---|---|---|
| `Region` | `region_id` | | `name` |
| `Country` | `iso3` | `region_id` → `Region` | `name` |
| `CountryYear` | `(iso3, year)` | `iso3` → `Country` | |
| `Climate` | `(iso3, year, month)` | `iso3` → `Country` | |
| `City` | `city_id` | `iso3` → `Country`, `part_of` → `City` | `(iso3, name)`, `geonames_id` |

### 5.3 From functional dependencies to tables

Dependencies that hold:
1. `iso3 → country, region` and `country → iso3`
2. `region → continent`
3. `iso3, year → the 16 yearly indicators`
4. `iso3, year, month → temperature, rainfall`
5. `iso3, city → the 7 prices, enough_data, the GeoNames place, its coordinates, part_of`
6. `geonames_id → iso3, city`: a place is one city, so `geonames_id` is a key of `City` too

One wide table with everything would repeat a country's name, region and yearly values for each month and each city. Grouping the dependencies by left side, as in 3NF synthesis, gives exactly our five tables. A full synthesis would add a table for the key of the wide relation, `(iso3, year, month, city)`. We leave it out, because prices have nothing to do with a given month. In each table every left side is a key, so all five are in **BCNF**. We then add short numeric ids for regions and cities.

### 5.4 Schema

The file to run is [sql/schema.sql](../sql/schema.sql), which also creates the indexes from section 6 and the view from section 7.6.

```sql
CREATE TABLE Region (
  region_id  SERIAL PRIMARY KEY,
  name       VARCHAR(60) NOT NULL UNIQUE,
  continent  VARCHAR(20) NOT NULL
             CHECK (continent IN ('Africa', 'Americas', 'Asia', 'Europe', 'Oceania'))
);

CREATE TABLE Country (
  iso3       CHAR(3) PRIMARY KEY,
  name       VARCHAR(100) NOT NULL UNIQUE,
  region_id  INT NOT NULL REFERENCES Region(region_id)
);

CREATE TABLE CountryYear (
  iso3                 CHAR(3)  REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  year                 SMALLINT CHECK (year BETWEEN 1900 AND 2100),
  -- happiness survey
  happiness            NUMERIC  CHECK (happiness BETWEEN 0 AND 10),
  social_support       NUMERIC  CHECK (social_support BETWEEN 0 AND 1),
  freedom              NUMERIC  CHECK (freedom BETWEEN 0 AND 1),
  corruption           NUMERIC  CHECK (corruption BETWEEN 0 AND 1),
  -- economy
  population           BIGINT   CHECK (population > 0),
  gdp_per_person       NUMERIC  CHECK (gdp_per_person > 0),
  unemployment         NUMERIC  CHECK (unemployment BETWEEN 0 AND 100),
  inflation            NUMERIC  CHECK (inflation > -100),
  -- health
  life_expectancy      NUMERIC  CHECK (life_expectancy BETWEEN 10 AND 100),
  infant_mortality     NUMERIC  CHECK (infant_mortality BETWEEN 0 AND 1000),
  adult_mortality      NUMERIC  CHECK (adult_mortality BETWEEN 0 AND 1000),
  physicians           NUMERIC  CHECK (physicians >= 0),
  air_pollution        NUMERIC  CHECK (air_pollution >= 0),
  -- society
  secondary_enrolment  NUMERIC  CHECK (secondary_enrolment >= 0),
  homicide_rate        NUMERIC  CHECK (homicide_rate >= 0),
  internet_users       NUMERIC  CHECK (internet_users BETWEEN 0 AND 100),
  PRIMARY KEY (iso3, year),
  -- the other survey answers exist only when the survey took place
  CHECK (happiness IS NOT NULL
         OR (social_support IS NULL AND freedom IS NULL AND corruption IS NULL))
);

CREATE TABLE Climate (
  iso3         CHAR(3)   REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  year         SMALLINT  CHECK (year BETWEEN 1900 AND 2100),
  month        SMALLINT  CHECK (month BETWEEN 1 AND 12),
  temperature  NUMERIC   NOT NULL CHECK (temperature BETWEEN -60 AND 50),
  rainfall     NUMERIC   NOT NULL CHECK (rainfall >= 0),
  PRIMARY KEY (iso3, year, month)
);

CREATE TABLE City (
  city_id           SERIAL PRIMARY KEY,
  name              VARCHAR(80) NOT NULL,
  iso3              CHAR(3)  NOT NULL REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  geonames_id       INT      UNIQUE,
  latitude          NUMERIC  CHECK (latitude BETWEEN -90 AND 90),
  longitude         NUMERIC  CHECK (longitude BETWEEN -180 AND 180),
  part_of           INT      REFERENCES City(city_id) ON DELETE SET NULL,
  rent_center       NUMERIC  CHECK (rent_center > 0),
  rent_outside      NUMERIC  CHECK (rent_outside > 0),
  salary            NUMERIC  CHECK (salary > 0),
  meal              NUMERIC  CHECK (meal > 0),
  transport_ticket  NUMERIC  CHECK (transport_ticket >= 0),
  utilities         NUMERIC  CHECK (utilities > 0),
  internet          NUMERIC  CHECK (internet > 0),
  enough_data       BOOLEAN  NOT NULL,
  UNIQUE (iso3, name),
  CHECK ((latitude IS NULL) = (longitude IS NULL)),
  CHECK (part_of <> city_id)
);
```

Enrolment has no upper limit, since gross rates can pass 100%. A ticket may cost 0, while every other price must be above 0. A year only has to be possible (1900–2100): our scope, 1990–2024, is set by the cleaning, so a new year of data needs no change to the schema.

### 5.5 Design choices to defend

- **Named columns, not one generic `Measurement` table.** Our first design stored every value in its own row. No table showed a country's data, and checking valid ranges needed a trigger. With named columns a `CHECK` is enough, and queries read like the question they answer.
- **One yearly table, not four.** Our second design split the yearly values into Happiness, Economy, Health and Society. They all had the key `(iso3, year)`, so most queries had to join them back together.
- **The cost of one yearly table is NULLs.** Only 2,359 of the 7,576 rows have a happiness survey. NULL means "no data". We keep the rows, as the lecture advises. A `CHECK` makes sure the other survey answers never appear without a score.
- **`Climate` is separate** because its key includes the month.
- **`Climate` refers to `Country`, not `CountryYear`.** Taiwan has climate for all 35 years but yearly data for only 16.
- **`city_id` as the key.** `(iso3, name)` also identifies a city and stays `UNIQUE`, but a short number is easier to use in links.
- **Two more keys for a city, because a name is not a place.** `(iso3, name)` stops the same text twice, and `geonames_id` stops the same place twice, such as "Ixtapa Zihuatanejo" and "Zihuatanejo". `geonames_id` may be NULL for the 40 cities without a place; `UNIQUE` allows that.
- **`part_of`: City related to itself, in two roles.** A borough points to the whole city. Deleting the city sets `part_of` to NULL (`ON DELETE SET NULL`), so the borough stays as a city of its own.
- **No many-to-many relationship.** HikeSmart has one between trails and attractions. Our data does not need one, so we do not invent it.
- **Cleaning records stay outside the database**, in `data/clean/`. The tables describe the world, not our process. The application reads `changes.csv` to mark estimated values.
- **Delete and update rules.** Deleting a country removes its yearly data, climate and cities, and changing its code changes it in all three (`ON UPDATE CASCADE`). Codes do change: Romania went from ROM to ROU, and our sources write Kosovo as both KSV and XKX. Deleting a region that still has countries is refused. `tests/test_constraints.py` tries every rule against the database.
- **Years are checked for being possible, not for our scope.** Changing a schema once a database is in use is expensive, so the scope lives in the cleaning, where changing it costs nothing.

## 6. Indexes

An index lets PostgreSQL find rows without reading the whole table. Every table has the indexes PostgreSQL makes by itself for its primary key and its `UNIQUE` constraints. We added three more in [sql/schema.sql](../sql/schema.sql):

```sql
CREATE INDEX idx_countryyear_year   ON CountryYear(year);
CREATE INDEX idx_climate_month_year ON Climate(month, year);
CREATE INDEX idx_city_rent          ON City(rent_center);
```

**Why these three.** The keys of `CountryYear` and `Climate` start with `iso3`, so they help with questions about one country. Ranking and searching ask about all countries in one year or one month, and the cities screen asks for rents below a limit. The three indexes serve those questions.

**Every index in the database:**

| Table | Index | Columns | Made by | Serves |
|---|---|---|---|---|
| Region | `region_pkey` | region_id | the primary key | joins from `Country` |
| Region | `region_name_key` | name | `UNIQUE` | keeps names unique |
| Country | `country_pkey` | iso3 | the primary key | joins from every other table |
| Country | `country_name_key` | name | `UNIQUE` | keeps names unique |
| CountryYear | `countryyear_pkey` | iso3, year | the primary key | one country over the years (Trends) |
| CountryYear | **`idx_countryyear_year`** | year | **us** | all countries in one year (Rank, Search, Similar) |
| Climate | `climate_pkey` | iso3, year, month | the primary key | the weather of chosen countries (Compare) |
| Climate | **`idx_climate_month_year`** | month, year | **us** | one month in all countries (Search) |
| City | `city_pkey` | city_id | the primary key | the city a borough belongs to |
| City | `city_iso3_name_key` | iso3, name | `UNIQUE` | the cities of one country |
| City | `city_geonames_id_key` | geonames_id | `UNIQUE` | keeps GeoNames ids unique |
| City | **`idx_city_rent`** | rent_center | **us** | cities below a maximum rent |

**What they do.** We ran each query of the application with `EXPLAIN ANALYZE`, with and without our three indexes, and took the median of 25 runs. Anyone can repeat it with `python sql/index_timing.py`, which drops the indexes inside a transaction and rolls it back, so the database does not change.

| Query | Without our indexes | With them | Indexes the plan reads |
|---|---|---|---|
| Countries with a mild, dry January over 10 years | 2.7 ms | **1.3 ms** | `idx_climate_month_year`, `idx_countryyear_year` |
| Countries that cannot be ranked | 11.4 ms | **3.4 ms** | `idx_countryyear_year` |
| Similar countries in one year | 2.1 ms | **1.2 ms** | `idx_countryyear_year` |
| Rank countries on 6 indicators for one year | 64 ms | **56 ms** | `idx_countryyear_year` |
| Cities with rent up to $150 | 1.1 ms | **0.75 ms** | `idx_city_rent` |
| Cities with rent up to $800 | 3.1 ms | 3.1 ms | none of ours |
| Weather of 2 countries over 10 years | 0.26 ms | 0.26 ms | `climate_pkey` |
| A country against its region over the years | 1.9 ms | 1.9 ms | `countryyear_pkey` |

Times differ between computers, so compare the two columns of a row, not one row with another.

- **`Climate` and `CountryYear` gain the most.** They are the largest tables, and these queries read one year or one month of them.
- **The ranking gains little.** Finding the rows of one year is a small part of its work. Most of the time goes to comparing every ranked country with every other, to find its place on each indicator. With window functions this was much faster, but we use only SQL from the course.
- **The rent index helps only for low limits.** $800 covers most cities, so reading the whole table is as fast, and PostgreSQL correctly ignores the index.
- **The last two queries need no index of ours.** They ask about chosen countries, and the primary keys, which start with `iso3`, already serve them.
- **No index on `Country(region_id)`.** In an earlier test PostgreSQL ignored it, because the table has only 217 rows.

**A type mismatch can disable an index.** Our first version of `compare_climate.sql` compared `iso3`, which is `CHAR(3)`, with a list of `TEXT`. PostgreSQL then could not use the primary key of `Climate`. Casting the list to `CHAR(3)` took the query from 5.9 to 0.26 ms.

## 7. What the system gives the user

| Screen | The user does | The system returns | SQL it shows |
|---|---|---|---|
| **Rank** | Picks a preset or sets how much each indicator matters, plus a year and optionally a region | Countries ordered by score, the reason for each score, and a "not ranked" list | Join, `GROUP BY` and `HAVING`, self-join |
| **Search** | Filters by region, indicators and climate, such as homicides below 2 and a mild January | Matching countries with their details | Joins, `GROUP BY`, `HAVING` |
| **Cities** | Sets a maximum rent and optionally a country | Cities with their prices, and what is left of a salary after rent, utilities and internet | Join, calculation, `ORDER BY` |
| **Compare** | Picks 2–4 countries and a year | Their values and monthly climate side by side, with the region average | Join, outer join for gaps |
| **Trends** | Picks a country and an indicator | A yearly line against the region average | `GROUP BY`, subquery |
| **Similar countries** | Picks a country and a year | The 5 closest countries | Self-join, Euclidean distance |

### 7.1 How the ranking works

1. **Importance.** The user gives each indicator an importance from 0 (ignore) to 5. Presets fill these in, and the user can change them.
2. **Value.** We use each country's values for the chosen year. The default is 2023, the last year with happiness scores.
3. **Points.** Each value becomes 0–100 points: the percentage of ranked countries it is at least as good as. For indicators where lower is better, such as homicides, the order is reversed.
4. **Score.** The weighted average of the points: `sum(importance × points) / sum(importance)`.
5. **Order.** Highest score first. Points are always computed over all ranked countries, so choosing a region filters the list without changing anyone's score.

**Why percentile points?** Our first design scaled values between the minimum and maximum. On real data one extreme country squeezed the rest together. For homicides, the median country already got 97 points out of 100, so giving safety a high importance changed little. Percentiles spread countries evenly. The cost is that they ignore how large a gap is: first and second place may be nearly equal or far apart. We therefore always show the real values too.

In SQL the points come from a self-join: each value is joined to the values of the same indicator that are equal or worse, and `COUNT` gives how many there are. Counting equal values gives full points to every country tied at the best value. The score divides only once, at the end, so countries with equal scores always share a rank. The window functions we used first, `CUME_DIST()` and `RANK()`, computed in floating point and split six such ties with the Balanced preset.

### 7.2 What each result shows

- Rank, country, region and total score.
- Points per indicator, so the user sees why a country is high or low.
- The real value.
- Countries that cannot be ranked, with the indicators they lack.

The score is relative to the user's choices. It is not an official measure of quality of life, and the application says so.

### 7.3 Presets

| Preset | Indicators (importance) |
|---|---|
| Balanced | Happiness, freedom, GDP per person, life expectancy, homicides, unemployment (3 each) |
| Family | Homicides (5), infant mortality, secondary enrolment, physicians (4 each), air pollution (2) |
| Career | GDP per person (5), unemployment (4), inflation (3), internet users (2) |

Adult mortality stops at 2015, so it is offered only for 2000–2015. Population is shown but never ranked.

With the Balanced preset, 101 countries can be ranked for 2023.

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

Scored countries are not surveyed every year, so 138 of the 164 have a score in 2023.

### 7.5 Similar countries

Euclidean distance over standardised GDP, life expectancy, unemployment and internet use, so no unit dominates.

### 7.6 The queries

Each file in [sql/queries/](../sql/queries) is one query, with its parameters explained at the top.

| File | Screen | What it uses |
|---|---|---|
| `rank.sql` | Rank | `GROUP BY` and `HAVING` (countries with every chosen indicator), self-join with `COUNT` (points), correlated subquery (rank), weighted average |
| `not_ranked.sql` | Rank | `CROSS JOIN`, `NOT EXISTS` |
| `search.sql` | Search | Join of four tables, `GROUP BY`, `HAVING` on the 10-year climate |
| `cities.sql` | Cities | Join, calculation, `City` joined with itself in two roles through an outer join (the city a borough belongs to), `NULLS LAST` |
| `compare.sql`, `compare_climate.sql` | Compare | Outer joins that keep missing values, averages per region |
| `trends.sql` | Trends | Subqueries in `WHERE` and `FROM`, outer join |
| `region_leader.sql` | Trends | Finding witnesses: the country with the region's best value each year, with `>= ALL` |
| `countries.sql` | All | Outer join and `COUNT(city_id)`, which gives 0 for a country without cities where `COUNT(*)` would give 1 |
| `indicators.sql` | All | `GROUP BY` with `MIN`, `MAX` and `COUNT(DISTINCT)` |
| `similar.sql` | Similar countries | Self-join, standard deviation from `SUM` and `COUNT`, Euclidean distance |

**The view `YearlyValue`** shows `CountryYear` with one row per value instead of one column per indicator. The user chooses the indicators, so without it the ranking would need SQL text built in Python. The view stores nothing, and the table keeps its named columns and constraints. It is built with `UNION ALL`, one `SELECT` per indicator. Its column `signed_value` is the value where higher is better and minus the value where lower is better, so one comparison, `>=`, means "at least as good" for every indicator.

**Only SQL from the course for the calculations.** Points, scores, ranks, averages and distances use joins, subqueries, `GROUP BY` and `HAVING`, outer joins and `UNION ALL` as taught. What only passes data to and from the screens may use more: JSON for the weights and for the details of a score, lists of countries, `ROUND` and `LIMIT`. `WITH` only names a subquery in `FROM`, so that it can be used twice. A test fails if a window function, `LATERAL`, `FILTER`, `CASE` or `STDDEV` appears.

**Try them:** `python sql/demo.py` runs all queries with example values, and `python sql/demo.py --plan rank` also shows how PostgreSQL runs one.

**How we know they are right:** `tests/test_queries.py` computes the answers again with pandas and compares. It also checks that a region filter does not change the world ranks, that all 217 countries are either ranked or listed as not ranked, and, with exact fractions, that countries with equal scores share a rank.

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
- Why are some values still missing, and why do you not fill every city price?
- Why does the alias list come before Jaccard?
- Why do you keep a ticket price of $0 but remove a salary of $1,000?
- Why did you keep a life expectancy of 12?
- Is the schema in BCNF, and why is there one yearly table?
- Most rows are climate data. What do they add?
- Why are there NULLs in the tables?
- Why is a key on (country, city name) not enough to prevent duplicate cities?
- How did a second source show that Kinshasa was in the wrong country?
- Which index does the ranking query use?
- Why percentiles and not minimum–maximum scaling?
- Why not estimate happiness for the missing countries?

## 10. Work order

After each step we update [report.md](report.md) in the same commit.

| Step | Output | Report section |
|---|---|---|
| 1. Datasets and cleaning plan (done) | This spec | Data sources, challenges (drafted) |
| 2. Schema (done) | `sql/schema.sql` | Database design |
| 3. Cleaning pipeline (done) | Download script, cleaning code, log, tests | Challenges: final numbers |
| 4. Load and index (done) | Filled database, `EXPLAIN` results | Design: indexes |
| 5. Queries (done) and backend | SQL files, API | Representative queries |
| 6. Frontend | The six screens | Application overview, screenshot |
| 7. Final pass | Report as a PDF of 5 pages or fewer, demo rehearsal | All |
