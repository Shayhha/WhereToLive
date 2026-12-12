# Apple-style design for the WhereToLive screens

Approved on 2026-12-12 from the mockup `frontend/dist/mockup.html` (not in git).

## Intent

The six screens should look polished and familiar in the evaluation meeting, so the examiners
understand each screen at a glance. The layout follows Nomad List (places ranked by what you care
about, filters, score bars on cards); the look follows apple.com.

## Goals

- One visual style for all six screens: light grey page, white rounded cards with soft shadows,
  the system font with large bold headings, a translucent bar at the top, one blue accent.
- Rank: profiles as a segmented control; each chosen indicator as a pill with its importance as
  dots, which changes on click; "+ Add". Results as cards: rank, country, region, a ring with the
  score out of 100, and a bar per indicator with the value and the place ("4th of 135"). Bars are
  green from 80, orange from 50, red below. A Cards / Table switch keeps the table.
- Search: a large name search, filters in use as blue chips with ×, results in one rounded list
  with sortable columns. The filter panel stays, restyled.
- Cities, Compare, Trends and Similar: same layouts and behaviour, restyled.
- Dark mode follows the computer's setting.

## Non-goals

- No change to the data, SQL, API or what each screen does.
- No new libraries or fonts to download.

## Anti-goals

- Colour must never be the only way to read a value: every bar keeps its number and place.
- No loss of keyboard use or labels for screen readers.

## Approaches

| Approach | Trade-off | Decision |
|---|---|---|
| Nomad List layout in Apple style | Most change, closest to what we rank and search | **Chosen** by the user from the mockup |
| Teleport (one page per place with score bars) | Good for Compare, weak for lists | Not chosen |
| Numbeo (dense tables) | Least change and least polish | Not chosen |

## Left to the builder

Spacing, the exact shades in dark mode, how importance pills change (each dot is a button that sets
the importance, and × removes the pill), and how charts take the new colours.
