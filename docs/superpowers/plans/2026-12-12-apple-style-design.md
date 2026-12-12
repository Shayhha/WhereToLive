# Apple-style screens Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restyle the six WhereToLive screens in Apple style, with Nomad List-style cards on Rank.

**Architecture:** Only `frontend/src` changes. One stylesheet holds the design tokens and shared
classes; a few small shared components (score ring, score bar, importance pill) serve Rank and
Compare. The data, SQL and API stay as they are.

**Tech Stack:** React 19, TypeScript, Vite, plain CSS. No new packages.

**Spec:** `docs/superpowers/specs/2026-12-12-apple-style-design.md`. The look to match is
`frontend/dist/mockup.html` (not in git; open it at http://localhost:8000/mockup.html).

## Global Constraints

- No change to `sql/`, `backend/`, `etl/` or `tests/`; `python -m pytest` stays at 88 passed.
- No new npm packages or downloaded fonts. Font stack: `-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI Variable", "Segoe UI", system-ui, sans-serif`.
- Light tokens: page `#f5f5f7`, card `#ffffff`, text `#1d1d1f`, secondary `#6e6e73`, line `#d2d2d7`, accent `#0071e3`, track `#e8e8ed`.
- Dark tokens (`prefers-color-scheme: dark`): page `#000000`, card `#1c1c1e`, text `#f5f5f7`, secondary `#a1a1a6`, line `#38383a`, accent `#2997ff`, track `#2c2c2e`.
- Score bar colours: green `#34c759` from 80, orange `#ff9f0a` from 50, red `#ff3b30` below 50. Every bar keeps its number and place next to it.
- Build with `npm run build` (needs Node 20.19+ or 22.12+; on this computer use VS Code's Node: `ELECTRON_RUN_AS_NODE=1 "<VS Code>/Code.exe" node_modules/vite/bin/vite.js build`).

## Review Focus

- A country that lacks one chosen indicator: its card shows that row as "No data" with an empty track, never a 0 bar.
- A long name such as "United Kingdom" or "Democratic Republic of the Congo" in a card: wraps, never overlaps the score ring.
- Dark mode: text, bars and chips stay readable; checked by screenshot in both schemes.
- Keyboard only: every importance dot, × and Cards/Table switch is reachable by Tab and shows a focus ring; each has an aria-label.
- A narrow window (375 px): cards in one column, the Search filter panel above the results, tables scroll inside their box.

---

### Task 1: Design tokens, page frame and shared controls

**Files:**
- Modify: `frontend/src/styles.css` (replace the colour tokens; restyle header, panel, buttons, selects, inputs, tables, chips, segmented, pills)
- Modify: `frontend/src/App.tsx` (translucent top bar: brand, then links)

**Interfaces:**
- Produces CSS classes used by later tasks: `.hero` (large centred heading + `.hero p`), `.card` (white, radius 22px, soft shadow), `.segmented` (grey track, the pressed button white and raised), `.pill`, `.chip.on` (blue filled chip with ×), `.list` (rounded white table container), `.track` + `.track > i` (6px bar).

- [ ] **Step 1:** Replace `:root` and the dark block in `styles.css` with the tokens from Global Constraints; set `body` font to the stack above and `letter-spacing: -0.01em`.
- [ ] **Step 2:** Restyle `.top` as the sticky translucent bar (`backdrop-filter: saturate(180%) blur(20px)`, 52px high, background page colour at 72%); current link in `--text`, others in `--text-2`.
- [ ] **Step 3:** Restyle shared controls: `.panel` and tables as `.card`-like containers (radius 18–22px, no hard border), `select`/`input` radius 10px, `button.primary` in accent, `.segmented` as in the mockup.
- [ ] **Step 4:** Build. Expected: `tsc` exit 0 and `✓ built`.
- [ ] **Step 5:** Open every screen; expected: the new colours and bar, nothing broken or unstyled.
- [ ] **Step 6:** Commit `frontend/src/styles.css frontend/src/App.tsx` — "Apple-style colours, type and shared controls".

### Task 2: Rank as cards

**Files:**
- Create: `frontend/src/components/Score.tsx`
- Modify: `frontend/src/screens/Rank.tsx`, `frontend/src/styles.css`

**Interfaces:**
- Consumes: `Ranked` from `api.ts` (`details[key] = {value, score, place, of}`, `missing: string[] | null`); `ordinal`, `indicatorValue` from `format.ts`; `Segmented` from `Controls.tsx`.
- Produces: `ScoreRing({ score }: { score: number })` — a ring filled to `score`% with the rounded score inside, `aria-label="Score 89 out of 100"`; `ScoreBar({ score }: { score: number | null })` — 6px track, colour by the thresholds above, empty when `null`; `ImportancePill({ label, value, onChange, onRemove })` — the label, five dot buttons (`aria-label="Importance 3 of 5"`, `aria-pressed`), and a × button `aria-label="Remove <label>"`.

- [ ] **Step 1:** Write `Score.tsx` with the three components above.
- [ ] **Step 2:** In `Rank.tsx`: a `.hero` ("Find where you'd love to live." and one line on the data); profiles as `Segmented` with Balanced, Family, Career, and "Custom" shown pressed when the weights match no profile; chosen indicators as `ImportancePill`s with a "+ Add" select; year and region as compact selects under them; the score explanation as one centred line.
- [ ] **Step 3:** Results: a `Segmented` Cards/Table switch (default Cards). Cards: a grid of `.card` with `#rank`, country, region, `ScoreRing`, and per chosen indicator a row with label, value, "4th of 135" and `ScoreBar`; a missing indicator shows "No data" and `ScoreBar score={null}`. Table: the current table. The not-ranked list stays under both.
- [ ] **Step 4:** Build; expected `tsc` exit 0. Open Rank: Balanced 2023 shows Kuwait first with 89; Venezuela's card shows "No data" for GDP per person.
- [ ] **Step 5:** Keyboard check: Tab reaches each dot, × and the switch with a visible focus ring.
- [ ] **Step 6:** Commit — "Show the ranking as cards with score rings and bars".

### Task 3: Search in the new style

**Files:**
- Modify: `frontend/src/screens/Search.tsx`, `frontend/src/styles.css`

**Interfaces:**
- Consumes: classes from Task 1; behaviour of `Search.tsx` is unchanged (same filters, popular searches, chips, sorting).

- [ ] **Step 1:** Add a `.hero` ("Search by what you need."); the name search becomes a large rounded box under it; popular searches as `.pill`s; filters in use as blue `.chip.on` with ×.
- [ ] **Step 2:** Results in a `.list` container; the filter panel as a rounded card, sticky, above the results below 760 px.
- [ ] **Step 3:** Build and open Search; expected: "Mild and dry winter" gives 22 countries, removing a chip updates the list, sorting by Country works.
- [ ] **Step 4:** Commit — "Restyle Search".

### Task 4: Cities, Compare, Trends and Similar

**Files:**
- Modify: `frontend/src/screens/Cities.tsx`, `Compare.tsx`, `Trends.tsx`, `Similar.tsx`, `frontend/src/components/LineChart.tsx` (colours only), `frontend/src/styles.css`

**Interfaces:**
- Consumes: `.hero`, `.card`, `.list`, `.segmented` from Task 1; `ScoreBar` is not used here.

- [ ] **Step 1:** Give each screen a smaller `.hero` heading (Cities "Find a city you can afford.", Compare "Compare countries side by side.", Trends "See how a country changed.", Similar "Find countries like this one."), controls in one rounded card, tables in `.list`.
- [ ] **Step 2:** Charts: series colours `#0071e3`, `#ff9f0a`, `#34c759`, `#af52de` (dark: `#2997ff`, `#ff9f0a`, `#30d158`, `#bf5af2`) as CSS variables; grid lines in `--line`.
- [ ] **Step 3:** Build and open the four screens; expected: same data as before, new look.
- [ ] **Step 4:** Commit — "Restyle Cities, Compare, Trends and Similar".

### Task 5: Check light, dark and narrow

**Files:** none unless a check fails.

- [ ] **Step 1:** Run `python -m pytest -q`; expected `88 passed`.
- [ ] **Step 2:** Screenshot all six screens in light and in dark (browser colour-scheme emulation); expected: readable text and bars in both.
- [ ] **Step 3:** Resize to 375 px; expected: one card column, filters above results, no page-wide horizontal scroll.
- [ ] **Step 4:** Check each item in Review Focus; fix in the owning task's files and commit — "Fix what the light, dark and narrow checks found".
