import { useState } from "react";
import { api, type Options } from "../api";
import { CountrySelect, Field, Problem, YearSelect } from "../components/Controls";
import { LineChart, type Series } from "../components/LineChart";
import { MONTHS, fixed, indicatorValue } from "../format";
import { useLoad } from "../hooks";

// A country keeps its colour slot while it is chosen, so removing one never repaints the others.
type Pick = { iso3: string; slot: number };
const SLOTS = [0, 1, 2, 3];

export function Compare({ options }: { options: Options }) {
  const [picks, setPicks] = useState<Pick[]>([
    { iso3: "ISR", slot: 0 },
    { iso3: "PRT", slot: 1 },
  ]);
  const [adding, setAdding] = useState("");
  const [year, setYear] = useState(2022);
  const codes = picks.map((p) => p.iso3);
  const result = useLoad(() => (codes.length >= 2 ? api.compare(codes, year) : null), [codes.join(","), year]);

  const names = Object.fromEntries(options.countries.map((c) => [c.iso3, c.country]));
  const color = (pick: Pick) => `var(--series-${pick.slot + 1})`;

  function add() {
    const used = new Set(picks.map((p) => p.slot));
    const slot = SLOTS.find((s) => !used.has(s));
    if (adding && slot !== undefined && !codes.includes(adding)) setPicks([...picks, { iso3: adding, slot }]);
    setAdding("");
  }

  const climate = result.data?.climate ?? [];
  const series = (field: "temperature" | "rainfall"): Series[] =>
    picks.map((pick) => ({
      key: pick.iso3,
      name: names[pick.iso3] ?? pick.iso3,
      color: color(pick),
      points: climate.filter((row) => row.iso3 === pick.iso3).map((row) => ({ x: row.month, y: row[field] })),
    }));
  const cell = (key: string, iso3: string) =>
    result.data?.indicators.find((row) => row.indicator === key && row.iso3 === iso3);

  return (
    <section>
      <div className="hero small">
        <h2>Compare countries side by side.</h2>
        <p>Choose 2 to 4 countries. Each value is shown next to the average of the country's region.</p>
      </div>

      <div className="panel row">
        <div className="chips" aria-label="Chosen countries">
          {picks.map((pick) => (
            <span key={pick.iso3} className="chip neutral">
              <span className="key" style={{ background: color(pick) }} />
              {names[pick.iso3]}
              <button
                type="button"
                className="remove"
                aria-label={`Remove ${names[pick.iso3]}`}
                onClick={() => setPicks(picks.filter((p) => p.iso3 !== pick.iso3))}
              >
                ×
              </button>
            </span>
          ))}
        </div>
        <Field label="Add a country">
          <CountrySelect
            countries={options.countries.filter((c) => !codes.includes(c.iso3))}
            value={adding}
            onChange={setAdding}
            empty="Choose…"
          />
        </Field>
        <button type="button" onClick={add} disabled={!adding || picks.length >= 4}>
          Add
        </button>
        <Field label="Year">
          <YearSelect value={year} onChange={setYear} />
        </Field>
      </div>

      {picks.length < 2 && <p className="muted">Choose at least 2 countries.</p>}
      <Problem message={result.error} />
      {result.data && picks.length >= 2 && (
        <div className={result.loading ? "results stale" : "results"}>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>{year}</th>
                  {picks.map((pick) => (
                    <th key={pick.iso3} className="num">
                      <span className="key" style={{ background: color(pick) }} />
                      {names[pick.iso3]}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {options.indicators.map((indicator) => (
                  <tr key={indicator.key}>
                    <td>
                      {indicator.label}
                      <span className="sub">{indicator.unit}</span>
                    </td>
                    {picks.map((pick) => {
                      const row = cell(indicator.key, pick.iso3);
                      return (
                        <td key={pick.iso3} className="num">
                          {indicatorValue(indicator.key, row?.value)}
                          <span className="sub">region {indicatorValue(indicator.key, row?.region_average)}</span>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3>A typical year: the average of {year - 9} to {year}</h3>
          <div className="charts">
            <LineChart
              title="Temperature, °C"
              series={series("temperature")}
              formatX={(m) => MONTHS[m - 1]}
              formatY={(t) => `${fixed(t, 0)}°`}
            />
            <LineChart
              title="Rain, mm per month"
              series={series("rainfall")}
              formatX={(m) => MONTHS[m - 1]}
              formatY={(r) => fixed(r, 0)}
            />
          </div>
          <details>
            <summary>The same as a table</summary>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Month</th>
                    {picks.map((pick) => (
                      <th key={pick.iso3} className="num">
                        {names[pick.iso3]}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {MONTHS.map((month, i) => (
                    <tr key={month}>
                      <td>{month}</td>
                      {picks.map((pick) => {
                        const row = climate.find((r) => r.iso3 === pick.iso3 && r.month === i + 1);
                        return (
                          <td key={pick.iso3} className="num">
                            {fixed(row?.temperature, 1)} °C
                            <span className="sub">{fixed(row?.rainfall, 0)} mm</span>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </div>
      )}
    </section>
  );
}
