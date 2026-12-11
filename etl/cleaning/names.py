"""Step 2: entity resolution. Give every spelling of a country name its ISO code.

Each stage only sees the names that the previous one could not resolve:
exact -> normalised -> sorted words -> manual alias -> 3-gram Jaccard.

The manual list runs before Jaccard, because Jaccard would match "Falkland Islands"
to "Aland Islands" (0.62) with more confidence than "United States" to its full name (0.50).
"""

import csv
import re
import unicodedata
from pathlib import Path

import pandas as pd

from .similarity import jaccard, levenshtein

ALIASES = Path(__file__).with_name("aliases.csv")
MIN_JACCARD = 0.45  # [N5]


def normalise(name):
    """[N2] Lowercase, without accents or punctuation: "Côte d'Ivoire" -> "cote d ivoire"."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z ]", " ", ascii_name.lower()).split())


def sort_words(name):
    """[N3] "Korea, Republic of" and "Republic of Korea" become equal."""
    return " ".join(sorted(normalise(name).split()))


def read_aliases():
    """[N4] name -> ISO code. An empty code means [N6]: known, but not one of our countries."""
    with open(ALIASES, encoding="utf-8", newline="") as file:
        return {row["name"]: row["iso3"] for row in csv.DictReader(file)}


def match_names(names, iso, aliases):
    """Return one row per name: name, iso3, method, matched_to, jaccard, edit_distance."""
    exact = dict(zip(iso["name"], iso["iso3"]))
    normalised = {normalise(name): code for name, code in exact.items()}
    by_words = {sort_words(name): code for name, code in exact.items()}
    official = {code: name for name, code in exact.items()}

    rows = []
    for name in sorted(names):
        if name in exact:
            code, method = exact[name], "exact"  # [N1]
        elif normalise(name) in normalised:
            code, method = normalised[normalise(name)], "normalised"
        elif sort_words(name) in by_words:
            code, method = by_words[sort_words(name)], "sorted words"
        elif name in aliases:
            code, method = aliases[name], "manual" if aliases[name] else "excluded"
        else:
            best = max(normalised, key=lambda other: jaccard(normalise(name), other))
            if jaccard(normalise(name), best) >= MIN_JACCARD:
                code, method = normalised[best], "jaccard"
            else:
                code, method = "", "unmatched"
        target = official.get(code, "")
        pair = (normalise(name), normalise(target))
        rows.append(
            {
                "name": name,
                "iso3": code,
                "method": method,
                "matched_to": target,
                "jaccard": round(jaccard(*pair), 2) if target else None,
                "edit_distance": levenshtein(*pair) if target else None,
            }
        )
    return pd.DataFrame(rows)


def require_all_matched(matches):
    """[N7] A new spelling must be added to aliases.csv, never dropped silently."""
    unmatched = matches.loc[matches["method"] == "unmatched", "name"].tolist()
    if unmatched:
        raise ValueError(f"Add these names to aliases.csv: {unmatched}")


def add_codes(table, matches):
    """Replace the country name by its ISO code. Excluded names are removed."""
    codes = dict(zip(matches["name"], matches["iso3"]))
    table = table.assign(iso3=table["country"].map(codes))
    return table[table["iso3"] != ""].drop(columns="country")


def clean_city_name(name):
    """[N8] The source writes some names with a stray mark: "`Ajman" -> "Ajman"."""
    return " ".join(name.replace("`", "").split())
