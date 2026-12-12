import { useState } from "react";
import { api, type Options } from "../api";
import { CountrySelect, Field, Problem } from "../components/Controls";
import { LineChart, type Series } from "../components/LineChart";
import { indicatorValue } from "../format";
import { useLoad } from "../hooks";

export function Trends({ options }: { options: Options }) {
  const [iso3, setIso3] = useState("ISR");
  const [key, setKey] = useState("life_expectancy");
  const result = useLoad(() => api.trends(iso3, key), [iso3, key]);

  const indicator = options.indicators.find((i) => i.key === key)!;
  const country = options.countries.find((c) => c.iso3 === iso3)!;
  const years = result.data?.years ?? [];
  const leaders = result.data?.leaders ?? [];

  // The region's best value each year, and who had it (two countries may share it).
  const best = new Map<number, { value: number; names: string[] }>();
  for (const row of leaders) {
    const entry = best.get(row.year) ?? { value: row.value, names: [] };
    entry.names.push(row.country);
    best.set(row.year, entry);
  }

  const series: Series[] = [
    {
      key: "country",
      name: country.country,
      color: "var(--series-1)",
      points: years.map((r) => ({ x: r.year, y: r.value })),
    },
    {
      key: "average",
      name: `${country.region} average`,
      color: "var(--series-2)",
      points: years.map((r) => ({ x: r.year, y: r.region_average })),
    },
  ];
  if (best.size) {
    series.push({
      key: "best",
      name: `Best in ${country.region}`,
      color: "var(--series-3)",
      points: [...best].map(([year, entry]) => ({ x: year, y: entry.value })),
    });
  }
  const format = (value: number) => indicatorValue(key, value);

  return (
    <section>
      <div className="hero small">
        <h2>See how a country changed.</h2>
        <p>A country against the average of its region, and against the best country of the region in each year.</p>
      </div>

      <div className="panel row">
        <Field label="Country">
          <CountrySelect countries={options.countries} value={iso3} onChange={setIso3} />
        </Field>
        <Field label="Indicator">
          <select value={key} onChange={(event) => setKey(event.target.value)}>
            {options.indicators.map((i) => (
              <option key={i.key} value={i.key}>
                {i.label}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <Problem message={result.error} />
      {result.data && (
        <div className={result.loading ? "results stale" : "results"}>
          <LineChart
            title={`${indicator.label} (${indicator.unit}), ${indicator.higher_is_better === false ? "lower is better" : indicator.higher_is_better ? "higher is better" : "neither is better"}`}
            series={series}
            formatX={String}
            formatY={format}
            note={(year) => (best.has(year) ? `Best: ${best.get(year)!.names.join(", ")}` : null)}
          />
          <details>
            <summary>The same as a table</summary>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th className="num">Year</th>
                    <th className="num">{country.country}</th>
                    <th className="num">Region average</th>
                    <th className="num">Best in region</th>
                    <th>Best country</th>
                  </tr>
                </thead>
                <tbody>
                  {years.map((row) => (
                    <tr key={row.year}>
                      <td className="num">{row.year}</td>
                      <td className="num">{indicatorValue(key, row.value)}</td>
                      <td className="num">
                        {indicatorValue(key, row.region_average)}
                        <span className="sub">{row.countries_in_average} countries</span>
                      </td>
                      <td className="num">{indicatorValue(key, best.get(row.year)?.value)}</td>
                      <td>{best.get(row.year)?.names.join(", ") ?? "–"}</td>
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
