# Cleaning rules

Every rule our cleaning applies, why we chose it, and where the code is. Each rule has an ID. Search for the ID, for example `[E1]`, to find the code that applies it.

The tables and experiments behind these decisions are in [spec.md, section 4](spec.md#4-cleaning-decisions).

## Run it

You need Python and PostgreSQL. The [README](../README.md#build-the-database) has the full setup.

```
python etl/download.py     fetch the raw data
python etl/clean.py        apply every rule below
python etl/validate.py     measure how accurate the result is
python etl/load.py         create the tables and load them
```

`clean.py` prints a fingerprint. It must be **`85bac2ef7a8f`** on both our computers. If it is not, a source was updated or a rule was changed.

## What the cleaning changes

| | Count |
|---|---|
| Original values kept | 288,066 |
| Wrong values repaired | 450 |
| Wrong values left empty | 36 |
| Missing values filled | 6,346 |
| Rows written | 103,791 |

`data/clean/changes.csv` lists every repaired, filled or emptied value with the original, and `data/clean/name_matches.csv` lists how every country name was matched.

**The order matters.** Names come first, because every other step needs the country code. Errors come before gaps, so that a wrong value is never used to fill another one.

## 1. Reading the files

Code: [sources.py](../etl/cleaning/sources.py)

| ID | Rule | Why |
|---|---|---|
| R1 | In the ISO file, do not treat `NA` as missing. In the city file, only `nan` and empty text are missing. | `NA` is Namibia's code. pandas would silently delete it. |
| R2 | Read the happiness history as Latin-1. | It is not UTF-8, so accented letters would fail. |
| R3 | Turn every yearly source into rows of country, year, field and value. | The World Bank has one column per year and the climate file is nested JSON. With one shape, the same rules work on all of them. |
| R4 | From the 2015–2019 happiness reports, take only the country names. | Their score is an average of three earlier years. Mixing it with single-year scores would create false conflicts. |
| R5 | From the WHO Kaggle file, load only adult mortality. | Its other columns are unreliable or covered better elsewhere. For example, about 55% of its population values are off by 5 times or more. |

## 2. Country names (entity resolution)

Code: [names.py](../etl/cleaning/names.py), [similarity.py](../etl/cleaning/similarity.py), [aliases.csv](../etl/cleaning/aliases.csv)

The sources spell country names in 260 ways. Each method only sees the names that the one before it could not match.

| ID | Rule | Names | Why |
|---|---|---|---|
| N1 | Exact match with the ISO name. | 198 | Certain, so it goes first. |
| N2 | Match after removing capitals, accents and punctuation. | 16 | "Curacao" and "Curaçao" differ only in writing. |
| N3 | Match after sorting the words. | 7 | "Republic of Korea" and "Korea, Republic of" have the same words. |
| N4 | Match from a list we wrote by hand. | 31 | "Ivory Coast" and "Laos" look nothing like their ISO names. This takes knowledge, not similarity. |
| N5 | Match by 3-gram Jaccard similarity of at least 0.45. | 4 | Finds close names, such as "United States". It runs after the list because alone it matches "Falkland Islands" to "Åland Islands" (0.62). |
| N6 | Remove Northern Cyprus and Somaliland. | 4 | They have no ISO code, so no country row could hold them. We lose only 4 survey rows. We do not add them to Somalia or Cyprus, because the surveys were separate. |
| N7 | Stop the run if a name is still unmatched. | 0 | A new spelling must be added to the list by a person. Otherwise its data would disappear silently. |
| N8 | Remove the stray `` ` `` from city names. | 16 cities | It is a typing mark in the source: "`Ajman" is Ajman. |

We also compute the Levenshtein distance of every match, but only for checking. It cannot decide alone, because "Iran" is one edit from "Iraq".

## 3. Consistency (dependencies)

Code: [consistency.py](../etl/cleaning/consistency.py)

| ID | Rule | Effect | Why |
|---|---|---|---|
| C1 | Add Kosovo, and give Taiwan a name and region. Change the climate code `KSV` to `XKX`. | 2 countries | Both have data, but the ISO list lacks Kosovo and gives Taiwan no region. This only groups them in the application and is not a political statement. |
| C2 | Keep only countries with at least one yearly value. | 217 countries | A country without data gives the user nothing. |
| C3 | Delete rows whose code is not one of our countries. | 49 World Bank groups, 29 climate places, 11 cities | Inclusion dependency: the foreign key needs an existing country. "Arab World" is not a country, so there is nothing to repair. |
| C4 | Keep the years 1990–2024. | | Recent enough to be useful, and 2025 is incomplete. |
| C5 | Take life expectancy from the World Bank, not from the WHO Kaggle file. | 420 conflicts of more than 3 years | Functional dependency: one country and year must have one value. The World Bank is closer to the official WHO data (1.24 years against 1.82) and covers more years. |
| C6 | Stop the run if a key appears twice. | 0 found | The primary keys must hold before we load. |

## 4. Wrong values (errors and outliers)

Code: [errors.py](../etl/cleaning/errors.py)

| ID | Rule | Flagged | Why |
|---|---|---|---|
| E1 | Adult mortality is wrong when it is below a third of the country's median. | 479 | The file lost digits: Afghanistan reads 316, **3**, 295. All 479 were wrong according to the official WHO data, and the rule found 84% of the wrong values. Two other rules we tested were worse. |
| E2 | Doctors per 1,000 people (`physicians`) is wrong for Italy in 2002 and for Antigua and Barbuda in 1993. Flagged by hand. | 2 | Italy reads 9.34 between 3.49 and 3.60, and Antigua 3.03 between 0.92 and 0.76. This is our judgement, because we have no second source. Guatemala in 1990 also jumps (0.78 between 0.26 and 0.25), but we keep it because its later values are near 0.9. |
| E3 | A city price is wrong when it is more than 10 times above or below the country's median. With fewer than 5 cities, compare with the world median: 20 times above or 50 times below. Never flag a city that the source marks as having enough reports. | 5 | Catches internet for $485,992 a month in Honiara. We use 10 times because rent in Mumbai is really 5 times the Indian median, and a limit of 7 would remove 7 more prices that may be real. Internet in Kabul ($716) is kept: enough people reported it, and other Afghan cities pay up to $226. |
| E4 | A price of 0 is never flagged. | 46 tickets kept | Some places have free public transport, such as Luxembourg. |
| E5 | No outlier rule for the other fields. | | Their extremes are real. Life expectancy of 12.2 in Rwanda in 1994 is the genocide. |
| E6 | Empty a wrong value, then try to fill it with the rules below. | 450 filled, 36 left empty | Update repair. It stays empty when we cannot estimate it reliably. |

**Known limit:** E1 misses 93 wrong values. We do not fix them with the official data, because we use that data to check ourselves.

## 5. Missing values (KNN)

Code: [impute.py](../etl/cleaning/impute.py)

| ID | Rule | Filled | Why |
|---|---|---|---|
| G1 | Fill a yearly gap with the average of the same country's 3 nearest years, at most 3 years away. The application marks these values as estimates. | 6,026 | A country changes slowly, so its nearest years are the best neighbours. For internet users the error was 1.9 points, against 28.7 for the overall mean. |
| G10 | When the near years all lie on one side of the gap, as after a country's last real value, use only the nearest one. | 1,702 of the 6,026 | The other years lie further back in time and pull the estimate into the past. For internet users this cut the error past the end of a series from 3.5 to 2.7 points. Dropping these fills instead would cut the countries the Balanced preset can rank in 2023 from 101 to 65. |
| G2 | Use only original values as neighbours. | | An estimate built on estimates would drift from the truth. |
| G3 | Never fill happiness or inflation. | | Happiness is what users compare, so it must be a real survey result. For inflation, the KNN error is 74% of the error of the overall mean, which is too weak. |
| G4 | Fill social support, freedom and corruption only in a year with a survey. | 101 | We complete a survey that took place. We do not invent one. |
| G5 | Never fill before a field's first year or after its last one. | | There is no data on one side, so it would be a guess. |
| G6 | Fill a city's rent with the average of the 5 most similar cities in the same country, only when its other rent is known. | 320 | It is about 17% off, against 26% for the country's median. Without the other rent it was no better than the median. |
| G7 | Leave the other city prices empty. | | KNN was no better than the country's median. |
| G8 | Delete a city that has none of the 7 prices. | 104 cities | The row would show nothing. |
| G9 | Fill nothing in the climate data, and stop the run if it has a gap. | 0 gaps | It is complete for our countries. |

**How G6 compares cities:** Euclidean distance over the other prices. We take the logarithm and standardise first, so that rent does not count more than the price of a meal. Two cities need at least 3 prices in common, and a city needs at least 3 neighbours.

## Changing a rule

1. Change the code and the row with the same ID here.
2. Run `python -m pytest`. If the counts changed on purpose, update them in `tests/test_clean_data.py`.
3. Run `clean.py` and update the fingerprint here, in the README and in the spec.
4. Push, so that both of us use the same rules.
