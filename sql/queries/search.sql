-- Find countries by region, indicators and climate. Every filter can be NULL, which turns it off.
--   year, region_id
--   min_happiness, min_gdp, min_life_expectancy, max_unemployment, max_homicide_rate
--   month                      1 to 12, or NULL for the whole year
--   min_temp, max_temp         average temperature, in Celsius
--   max_rain                   average rain per month, in mm
--
-- Climate is the average of the 10 years up to the chosen one, so one odd year does not decide.
-- A country without a value does not pass a filter on that value.
SELECT c.iso3, c.name AS country, r.name AS region,
       cy.happiness, cy.gdp_per_person, cy.life_expectancy, cy.unemployment, cy.homicide_rate,
       ROUND(AVG(m.temperature), 1) AS temperature,
       ROUND(AVG(m.rainfall), 0)    AS rainfall
FROM Country c
JOIN Region r       ON r.region_id = c.region_id
JOIN CountryYear cy ON cy.iso3 = c.iso3 AND cy.year = %(year)s
JOIN Climate m      ON m.iso3 = c.iso3 AND m.year BETWEEN %(year)s - 9 AND %(year)s
WHERE (%(region_id)s::int IS NULL               OR r.region_id = %(region_id)s::int)
  AND (%(min_happiness)s::numeric IS NULL       OR cy.happiness >= %(min_happiness)s::numeric)
  AND (%(min_gdp)s::numeric IS NULL             OR cy.gdp_per_person >= %(min_gdp)s::numeric)
  AND (%(min_life_expectancy)s::numeric IS NULL OR cy.life_expectancy >= %(min_life_expectancy)s::numeric)
  AND (%(max_unemployment)s::numeric IS NULL    OR cy.unemployment <= %(max_unemployment)s::numeric)
  AND (%(max_homicide_rate)s::numeric IS NULL   OR cy.homicide_rate <= %(max_homicide_rate)s::numeric)
  AND (%(month)s::int IS NULL                   OR m.month = %(month)s::int)
GROUP BY c.iso3, r.region_id, cy.iso3, cy.year
HAVING (%(min_temp)s::numeric IS NULL OR AVG(m.temperature) >= %(min_temp)s::numeric)
   AND (%(max_temp)s::numeric IS NULL OR AVG(m.temperature) <= %(max_temp)s::numeric)
   AND (%(max_rain)s::numeric IS NULL OR AVG(m.rainfall) <= %(max_rain)s::numeric)
ORDER BY cy.happiness DESC NULLS LAST, c.name;
