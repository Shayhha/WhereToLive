import { useState } from "react";
import { api, type Options, type SearchRow } from "../api";
import { Field, Problem, RegionSelect, SortHeader, YearSelect } from "../components/Controls";
import { MONTHS, fixed, indicatorValue } from "../format";
import { useLoad, useSettled, useSort } from "../hooks";

// Every filter is a list of plain choices, as on a shopping site; "" means any.
type Choice = { text: string; params: Record<string, number> };
type Filter = { key: string; label: string; choices: Choice[] };

const FILTERS: Filter[] = [
  {
    key: "happiness",
    label: "Happiness",
    choices: [
      { text: "5 or more out of 10", params: { min_happiness: 5 } },
      { text: "6 or more out of 10", params: { min_happiness: 6 } },
      { text: "7 or more out of 10", params: { min_happiness: 7 } },
    ],
  },
  {
    key: "gdp",
    label: "Income (GDP per person)",
    choices: [
      { text: "$10,000 or more", params: { min_gdp: 10000 } },
      { text: "$25,000 or more", params: { min_gdp: 25000 } },
      { text: "$50,000 or more", params: { min_gdp: 50000 } },
    ],
  },
  {
    key: "life",
    label: "Life expectancy",
    choices: [
      { text: "70 years or more", params: { min_life_expectancy: 70 } },
      { text: "75 years or more", params: { min_life_expectancy: 75 } },
      { text: "80 years or more", params: { min_life_expectancy: 80 } },
    ],
  },
  {
    key: "jobs",
    label: "Unemployment",
    choices: [
      { text: "Below 10%", params: { max_unemployment: 10 } },
      { text: "Below 5%", params: { max_unemployment: 5 } },
    ],
  },
  {
    key: "safety",
    label: "Safety (homicides per 100,000 people)",
    choices: [
      { text: "Below 5", params: { max_homicide_rate: 5 } },
      { text: "Below 2: safe", params: { max_homicide_rate: 2 } },
      { text: "Below 1: very safe", params: { max_homicide_rate: 1 } },
    ],
  },
  {
    key: "temperature",
    label: "Temperature",
    choices: [
      { text: "Cold: below 10 °C", params: { max_temp: 10 } },
      { text: "Mild: 10 to 20 °C", params: { min_temp: 10, max_temp: 20 } },
      { text: "Warm: 20 to 27 °C", params: { min_temp: 20, max_temp: 27 } },
      { text: "Hot: above 27 °C", params: { min_temp: 27 } },
    ],
  },
  {
    key: "rain",
    label: "Rain",
    choices: [
      { text: "Dry: below 50 mm a month", params: { max_rain: 50 } },
      { text: "Moderate: below 100 mm a month", params: { max_rain: 100 } },
    ],
  },
];

type Picked = Record<string, number>; // filter key -> index of the chosen choice

const QUICK: { text: string; picked: Picked; month: number | null }[] = [
  { text: "Safe and wealthy", picked: { safety: 1, gdp: 1 }, month: null },
  { text: "Mild and dry winter", picked: { temperature: 1, rain: 0 }, month: 1 },
  { text: "Happy and healthy", picked: { happiness: 1, life: 1 }, month: null },
];

type Column = "country" | "happiness" | "gdp_per_person" | "life_expectancy" | "unemployment" | "homicide_rate" | "temperature" | "rainfall";

export function Search({ options }: { options: Options }) {
  const [year, setYear] = useState(2022);
  const [regionId, setRegionId] = useState<number | null>(null);
  const [month, setMonth] = useState<number | null>(QUICK[0].month);
  const [picked, setPicked] = useState<Picked>(QUICK[0].picked);
  const [name, setName] = useState("");

  const params: Record<string, number | null> = { year, region_id: regionId, month };
  for (const [key, index] of Object.entries(picked)) {
    Object.assign(params, FILTERS.find((f) => f.key === key)!.choices[index].params);
  }
  const request = useSettled(JSON.stringify(params), 200);
  const result = useLoad(() => api.search(JSON.parse(request)), [request]);

  const rows = (result.data ?? []).filter((row) => row.country.toLowerCase().includes(name.trim().toLowerCase()));
  const { sorted, order, sortBy } = useSort<SearchRow, Column>(rows, { key: "happiness", descending: true }, (row, key) => row[key]);

  const pick = (key: string, value: string) => {
    const next = { ...picked };
    if (value === "") delete next[key];
    else next[key] = Number(value);
    setPicked(next);
  };
  const active = Object.entries(picked).map(([key, index]) => {
    const filter = FILTERS.find((f) => f.key === key)!;
    const when = month && (key === "temperature" || key === "rain") ? ` in ${LONG_MONTHS[month - 1]}` : "";
    return { key, text: `${filter.label.split(" (")[0]}${when}: ${filter.choices[index].text}` };
  });
  const climateIsOn = "temperature" in picked || "rain" in picked;
  const header = (column: Column, label: string, numeric = true) => (
    <SortHeader label={label} column={column} order={order} onSort={sortBy} numeric={numeric} ascendingFirst={!numeric} />
  );

  return (
    <section>
      <div className="hero small">
        <h2>Search by what you need.</h2>
        <p>Choose what matters on the left; the list updates as you go.</p>
      </div>
      <div className="searchbox">
        <span aria-hidden="true">⌕</span>
        <input
          type="search"
          placeholder="Search by country name"
          aria-label="Search by country name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </div>

      <div className="quick">
        <span className="muted small">Popular:</span>
        {QUICK.map((q) => (
          <button
            key={q.text}
            type="button"
            className="pill"
            onClick={() => {
              setPicked(q.picked);
              setMonth(q.month);
            }}
          >
            {q.text}
          </button>
        ))}
      </div>

      <div className="layout">
        <aside className="panel filters" aria-label="Filters">
          <Field label="Region">
            <RegionSelect regions={options.regions} value={regionId} onChange={setRegionId} />
          </Field>
          {FILTERS.map((filter) => (
            <div key={filter.key}>
              {filter.key === "temperature" && (
                <Field label="Weather in">
                  <select value={month ?? ""} onChange={(e) => setMonth(e.target.value ? Number(e.target.value) : null)}>
                    <option value="">The whole year (average)</option>
                    {MONTHS.map((m, i) => (
                      <option key={m} value={i + 1}>
                        {LONG_MONTHS[i]}
                      </option>
                    ))}
                  </select>
                </Field>
              )}
              <Field label={filter.label}>
                <select value={picked[filter.key] ?? ""} onChange={(e) => pick(filter.key, e.target.value)}>
                  <option value="">Any</option>
                  {filter.choices.map((choice, i) => (
                    <option key={choice.text} value={i}>
                      {choice.text}
                    </option>
                  ))}
                </select>
              </Field>
            </div>
          ))}
          <Field label="Data from the year">
            <YearSelect value={year} onChange={setYear} />
          </Field>
        </aside>

        <div>
          <div className="toolbar">
            <span>
              <strong>{sorted.length}</strong> {sorted.length === 1 ? "country matches" : "countries match"}
            </span>
          </div>
          {(active.length > 0 || regionId !== null) && (
            <div className="chips" aria-label="Filters in use">
              {active.map((a) => (
                <span key={a.key} className="chip">
                  {a.text}
                  <button type="button" className="remove" aria-label={`Remove ${a.text}`} onClick={() => pick(a.key, "")}>
                    ×
                  </button>
                </span>
              ))}
              <button
                type="button"
                className="quiet"
                onClick={() => {
                  setPicked({});
                  setRegionId(null);
                  setMonth(null);
                }}
              >
                Clear all
              </button>
            </div>
          )}

          <Problem message={result.error} />
          {result.data && (
            <div className={result.loading ? "results stale" : "results"}>
              {sorted.length === 0 ? (
                <p className="empty">No country matches all of these. Try removing a filter.</p>
              ) : (
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        {header("country", "Country", false)}
                        {header("happiness", "Happiness")}
                        {header("gdp_per_person", "GDP per person")}
                        {header("life_expectancy", "Life expectancy")}
                        {header("unemployment", "Unemployment")}
                        {header("homicide_rate", "Homicides")}
                        {header("temperature", month ? `Temp. in ${MONTHS[month - 1]}` : "Temp. (year)")}
                        {header("rainfall", month ? `Rain in ${MONTHS[month - 1]}` : "Rain (month avg.)")}
                      </tr>
                    </thead>
                    <tbody>
                      {sorted.map((row) => (
                        <tr key={row.iso3}>
                          <td>
                            {row.country}
                            <span className="sub">{row.region}</span>
                          </td>
                          <td className="num">{indicatorValue("happiness", row.happiness)}</td>
                          <td className="num">{indicatorValue("gdp_per_person", row.gdp_per_person)}</td>
                          <td className="num">{indicatorValue("life_expectancy", row.life_expectancy)}</td>
                          <td className="num">{indicatorValue("unemployment", row.unemployment)}</td>
                          <td className="num">{indicatorValue("homicide_rate", row.homicide_rate)}</td>
                          <td className="num">{fixed(row.temperature, 1)} °C</td>
                          <td className="num">{fixed(row.rainfall, 0)} mm</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="hint">
                Data from {year}. {climateIsOn || month ? "Weather is the average of the 10 years up to then. " : ""}
                A country with no data for a filter you set is left out. Click a column to sort by it.
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

const LONG_MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];
