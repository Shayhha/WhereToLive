-- Every indicator with the years and the number of countries that have a value. The screens use
-- it to offer only years with data, for example adult mortality only for 2000-2015.
SELECT indicator, MIN(year) AS first_year, MAX(year) AS last_year,
       COUNT(DISTINCT iso3) AS countries
FROM YearlyValue
GROUP BY indicator
ORDER BY indicator;
