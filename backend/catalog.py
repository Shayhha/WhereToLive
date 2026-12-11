"""What the screens need to know about the indicators, and the presets.

This is text for the screens, not data about countries, so it is not a table. Which way is better
must match the view YearlyValue in sql/schema.sql; a test checks that it does.
"""

# key -> (label, unit, higher is better). None: shown, but never ranked.
INDICATORS = {
    "happiness": ("Happiness", "life rating, 0 to 10", True),
    "social_support": ("Social support", "share with someone to count on", True),
    "freedom": ("Freedom", "share satisfied with their freedom", True),
    "corruption": ("Corruption", "share who see it as widespread", False),
    "population": ("Population", "people", None),
    "gdp_per_person": ("GDP per person", "dollars, adjusted for prices", True),
    "unemployment": ("Unemployment", "% of the workforce", False),
    "inflation": ("Inflation", "% per year", False),
    "life_expectancy": ("Life expectancy", "years", True),
    "infant_mortality": ("Infant mortality", "deaths per 1,000 births", False),
    "adult_mortality": ("Adult mortality", "deaths between 15 and 60, per 1,000", False),
    "physicians": ("Doctors", "per 1,000 people", True),
    "air_pollution": ("Air pollution", "PM2.5, micrograms per m³", False),
    "secondary_enrolment": ("Secondary school", "pupils, % of the age group", True),
    "homicide_rate": ("Homicides", "per 100,000 people", False),
    "internet_users": ("Internet users", "% of people", True),
}

RANKABLE = {key for key, (_, _, better) in INDICATORS.items() if better is not None}

# Importance from 1 to 5; indicators that are left out count 0.
PRESETS = {
    "Balanced": {
        "happiness": 3, "freedom": 3, "gdp_per_person": 3,
        "life_expectancy": 3, "homicide_rate": 3, "unemployment": 3,
    },
    "Family": {
        "homicide_rate": 5, "infant_mortality": 4, "secondary_enrolment": 4,
        "physicians": 4, "air_pollution": 2,
    },
    "Career": {"gdp_per_person": 5, "unemployment": 4, "inflation": 3, "internet_users": 2},
}
