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
CREATE TABLE City (
  city_id           SERIAL PRIMARY KEY,
  name              VARCHAR(80) NOT NULL,
  iso3              CHAR(3)  NOT NULL REFERENCES Country(iso3) ON DELETE CASCADE ON UPDATE CASCADE,
  rent_center       NUMERIC  CHECK (rent_center > 0),        -- 1 bedroom, city centre
  rent_outside      NUMERIC  CHECK (rent_outside > 0),       -- 1 bedroom, outside the centre
  salary            NUMERIC  CHECK (salary > 0),             -- average, after tax
  meal              NUMERIC  CHECK (meal > 0),               -- cheap restaurant
  transport_ticket  NUMERIC  CHECK (transport_ticket >= 0),  -- one way, 0 where transport is free
  utilities         NUMERIC  CHECK (utilities > 0),
  internet          NUMERIC  CHECK (internet > 0),
  enough_data       BOOLEAN  NOT NULL,                       -- did enough people report prices?
  UNIQUE (iso3, name)                                        -- two countries may share a city name
);


-- The primary keys above start with iso3, so they help with questions about one country.
-- These indexes help with questions about all countries or cities at once.
CREATE INDEX idx_countryyear_year   ON CountryYear(year);      -- rank countries in one year
CREATE INDEX idx_climate_month_year ON Climate(month, year);   -- search by climate, such as a mild January
CREATE INDEX idx_city_rent          ON City(rent_center);      -- cities below a maximum rent


-- CountryYear again, with one row per value instead of one column per indicator. A view stores
-- nothing. It lets one query handle any choice of indicators. Values that are NULL are left out.
CREATE VIEW YearlyValue AS
SELECT cy.iso3, cy.year, v.indicator, v.value, v.higher_is_better
FROM CountryYear cy
CROSS JOIN LATERAL (VALUES
  ('happiness',           cy.happiness,           TRUE),
  ('social_support',      cy.social_support,      TRUE),
  ('freedom',             cy.freedom,             TRUE),
  ('corruption',          cy.corruption,          FALSE),
  ('population',          cy.population,          NULL),   -- shown, but neither high nor low is better
  ('gdp_per_person',      cy.gdp_per_person,      TRUE),
  ('unemployment',        cy.unemployment,        FALSE),
  ('inflation',           cy.inflation,           FALSE),
  ('life_expectancy',     cy.life_expectancy,     TRUE),
  ('infant_mortality',    cy.infant_mortality,    FALSE),
  ('adult_mortality',     cy.adult_mortality,     FALSE),
  ('physicians',          cy.physicians,          TRUE),
  ('air_pollution',       cy.air_pollution,       FALSE),
  ('secondary_enrolment', cy.secondary_enrolment, TRUE),
  ('homicide_rate',       cy.homicide_rate,       FALSE),
  ('internet_users',      cy.internet_users,      TRUE)
) AS v(indicator, value, higher_is_better)
WHERE v.value IS NOT NULL;
