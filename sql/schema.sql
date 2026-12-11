-- WhereToLive: database schema (PostgreSQL 18)
--
--   Region 1--N Country 1--N CountryYear   one row per country and year
--                       1--N Climate       one row per country and month
--                       1--N City          one row per city
--
-- NULL means "no data". The reasons behind the design are in docs/spec.md, section 5.
--
-- Rows that belong to a country follow it: deleting the country deletes them, and changing its
-- code changes it in every table. A region that still has countries cannot be deleted.
-- Years are only checked for being possible. Our scope, 1990-2024, is set by the cleaning, so a
-- new year of data needs no change here. tests/test_constraints.py tries all of these rules.


-- A part of the world, such as Western Asia.
CREATE TABLE Region (
  region_id  SERIAL PRIMARY KEY,
  name       VARCHAR(60) NOT NULL UNIQUE,
  continent  VARCHAR(20) NOT NULL
             CHECK (continent IN ('Africa', 'Americas', 'Asia', 'Europe', 'Oceania'))
);


CREATE TABLE Country (
  iso3       CHAR(3) PRIMARY KEY,                        -- international code, such as ISR
  name       VARCHAR(100) NOT NULL UNIQUE,
  region_id  INT NOT NULL REFERENCES Region(region_id)   -- a region in use cannot be deleted
);


-- Weak entity of Country: the 16 yearly indicators.
CREATE TABLE CountryYear (
  iso3                 CHAR(3)  REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  year                 SMALLINT CHECK (year BETWEEN 1900 AND 2100),

  -- Happiness survey (2005-2023)
  happiness            NUMERIC  CHECK (happiness BETWEEN 0 AND 10),        -- life rating
  social_support       NUMERIC  CHECK (social_support BETWEEN 0 AND 1),    -- share of people
  freedom              NUMERIC  CHECK (freedom BETWEEN 0 AND 1),           -- share of people
  corruption           NUMERIC  CHECK (corruption BETWEEN 0 AND 1),        -- share who see it as widespread

  -- Economy
  population           BIGINT   CHECK (population > 0),
  gdp_per_person       NUMERIC  CHECK (gdp_per_person > 0),                -- dollars, adjusted for prices
  unemployment         NUMERIC  CHECK (unemployment BETWEEN 0 AND 100),    -- % of the workforce
  inflation            NUMERIC  CHECK (inflation > -100),                  -- % per year, can be negative

  -- Health
  life_expectancy      NUMERIC  CHECK (life_expectancy BETWEEN 10 AND 100),   -- years
  infant_mortality     NUMERIC  CHECK (infant_mortality BETWEEN 0 AND 1000),  -- per 1,000 births
  adult_mortality      NUMERIC  CHECK (adult_mortality BETWEEN 0 AND 1000),   -- per 1,000 people
  physicians           NUMERIC  CHECK (physicians >= 0),                      -- doctors per 1,000 people
  air_pollution        NUMERIC  CHECK (air_pollution >= 0),                   -- PM2.5, micrograms per m3

  -- Society
  secondary_enrolment  NUMERIC  CHECK (secondary_enrolment >= 0),          -- %, can pass 100
  homicide_rate        NUMERIC  CHECK (homicide_rate >= 0),                -- per 100,000 people
  internet_users       NUMERIC  CHECK (internet_users BETWEEN 0 AND 100),  -- % of people

  PRIMARY KEY (iso3, year),

  -- The other survey answers exist only when the survey took place.
  CHECK (happiness IS NOT NULL
         OR (social_support IS NULL AND freedom IS NULL AND corruption IS NULL))
);


-- Weak entity of Country: the monthly climate.
CREATE TABLE Climate (
  iso3         CHAR(3)   REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  year         SMALLINT  CHECK (year BETWEEN 1900 AND 2100),
  month        SMALLINT  CHECK (month BETWEEN 1 AND 12),
  temperature  NUMERIC   NOT NULL CHECK (temperature BETWEEN -60 AND 50),  -- average, in Celsius
  rainfall     NUMERIC   NOT NULL CHECK (rainfall >= 0),                   -- total, in mm
  PRIMARY KEY (iso3, year, month)
);


-- City prices from 2022, in US dollars. Rent, salary, utilities and internet are per month.
-- geonames_id is the place in GeoNames, a public list of places. (iso3, name) only compares the
-- text, so "NYC" and "New York City" would both fit; one place, one geonames_id.
CREATE TABLE City (
  city_id           SERIAL PRIMARY KEY,
  name              VARCHAR(80) NOT NULL,
  iso3              CHAR(3)  NOT NULL REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  geonames_id       INT      UNIQUE,                         -- NULL when no place was found
  latitude          NUMERIC  CHECK (latitude BETWEEN -90 AND 90),
  longitude         NUMERIC  CHECK (longitude BETWEEN -180 AND 180),
  part_of           INT      REFERENCES City(city_id) ON DELETE SET NULL,  -- a borough of that city
  rent_center       NUMERIC  CHECK (rent_center > 0),        -- 1 bedroom, city centre
  rent_outside      NUMERIC  CHECK (rent_outside > 0),       -- 1 bedroom, outside the centre
  salary            NUMERIC  CHECK (salary > 0),             -- average, after tax
  meal              NUMERIC  CHECK (meal > 0),               -- cheap restaurant
  transport_ticket  NUMERIC  CHECK (transport_ticket >= 0),  -- one way, 0 where transport is free
  utilities         NUMERIC  CHECK (utilities > 0),
  internet          NUMERIC  CHECK (internet > 0),
  enough_data       BOOLEAN  NOT NULL,                       -- did enough people report prices?
  UNIQUE (iso3, name),                                       -- two countries may share a city name
  CHECK ((latitude IS NULL) = (longitude IS NULL)),          -- both or neither
  CHECK (part_of <> city_id)                                 -- a city is not part of itself
);


-- The primary keys above start with iso3, so they help with questions about one country.
-- These indexes help with questions about all countries or cities at once.
CREATE INDEX idx_countryyear_year   ON CountryYear(year);      -- rank countries in one year
CREATE INDEX idx_climate_month_year ON Climate(month, year);   -- search by climate, such as a mild January
CREATE INDEX idx_city_rent          ON City(rent_center);      -- cities below a maximum rent


-- CountryYear again, with one row per value instead of one column per indicator. A view stores
-- nothing. It lets one query handle any choice of indicators. Values that are NULL are left out.
--   higher_is_better  TRUE or FALSE; NULL for population, which is shown but never ranked
--   signed_value      the value where higher is better, minus the value where lower is better,
--                     so "at least as good as" is always signed_value >=, whatever the indicator
CREATE VIEW YearlyValue (iso3, year, indicator, value, higher_is_better, signed_value) AS
          SELECT iso3, year, 'happiness',           happiness,           TRUE,  happiness            FROM CountryYear WHERE happiness IS NOT NULL
UNION ALL SELECT iso3, year, 'social_support',      social_support,      TRUE,  social_support       FROM CountryYear WHERE social_support IS NOT NULL
UNION ALL SELECT iso3, year, 'freedom',             freedom,             TRUE,  freedom              FROM CountryYear WHERE freedom IS NOT NULL
UNION ALL SELECT iso3, year, 'corruption',          corruption,          FALSE, -corruption          FROM CountryYear WHERE corruption IS NOT NULL
UNION ALL SELECT iso3, year, 'population',          population,          NULL,  NULL                 FROM CountryYear WHERE population IS NOT NULL
UNION ALL SELECT iso3, year, 'gdp_per_person',      gdp_per_person,      TRUE,  gdp_per_person       FROM CountryYear WHERE gdp_per_person IS NOT NULL
UNION ALL SELECT iso3, year, 'unemployment',        unemployment,        FALSE, -unemployment        FROM CountryYear WHERE unemployment IS NOT NULL
UNION ALL SELECT iso3, year, 'inflation',           inflation,           FALSE, -inflation           FROM CountryYear WHERE inflation IS NOT NULL
UNION ALL SELECT iso3, year, 'life_expectancy',     life_expectancy,     TRUE,  life_expectancy      FROM CountryYear WHERE life_expectancy IS NOT NULL
UNION ALL SELECT iso3, year, 'infant_mortality',    infant_mortality,    FALSE, -infant_mortality    FROM CountryYear WHERE infant_mortality IS NOT NULL
UNION ALL SELECT iso3, year, 'adult_mortality',     adult_mortality,     FALSE, -adult_mortality     FROM CountryYear WHERE adult_mortality IS NOT NULL
UNION ALL SELECT iso3, year, 'physicians',          physicians,          TRUE,  physicians           FROM CountryYear WHERE physicians IS NOT NULL
UNION ALL SELECT iso3, year, 'air_pollution',       air_pollution,       FALSE, -air_pollution       FROM CountryYear WHERE air_pollution IS NOT NULL
UNION ALL SELECT iso3, year, 'secondary_enrolment', secondary_enrolment, TRUE,  secondary_enrolment  FROM CountryYear WHERE secondary_enrolment IS NOT NULL
UNION ALL SELECT iso3, year, 'homicide_rate',       homicide_rate,       FALSE, -homicide_rate       FROM CountryYear WHERE homicide_rate IS NOT NULL
UNION ALL SELECT iso3, year, 'internet_users',      internet_users,      TRUE,  internet_users       FROM CountryYear WHERE internet_users IS NOT NULL;
