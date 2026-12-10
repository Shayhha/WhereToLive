"""String similarity from the cleaning lecture, written by us."""


def trigrams(text):
    """All substrings of length 3: "iran" -> {"ira", "ran"}."""
    return {text[i : i + 3] for i in range(len(text) - 2)}


def jaccard(a, b):
    """Shared 3-grams divided by all 3-grams. 1 means the same set, 0 means nothing in common."""
    grams_a, grams_b = trigrams(a), trigrams(b)
    union = grams_a | grams_b
    return len(grams_a & grams_b) / len(union) if union else 0.0


def levenshtein(a, b):
    """The fewest insertions, deletions and replacements that turn a into b."""
    previous = list(range(len(b) + 1))  # distance from "" to every prefix of b
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,  # delete char_a
                    current[j - 1] + 1,  # insert char_b
                    previous[j - 1] + (char_a != char_b),  # replace, free if equal
                )
            )
        previous = current
    return previous[-1]
