import { useState } from "react";
import { api, type Indicator, type Options } from "../api";
import { Field, Problem, RegionSelect, YearSelect } from "../components/Controls";
import { fixed, indicatorValue } from "../format";
import { useLoad, useSettled } from "../hooks";

type Request = { chosen: Record<string, number>; year: number; regionId: number | null };

export function Rank({ options }: { options: Options }) {
  const rankable = options.indicators.filter((i) => i.higher_is_better !== null);
  const labels = Object.fromEntries(options.indicators.map((i) => [i.key, i.label]));
  const [weights, setWeights] = useState<Record<string, number>>({ ...options.presets.Balanced });
  const [year, setYear] = useState(2023);
  const [regionId, setRegionId] = useState<number | null>(null);

  const covers = (i: Indicator) => i.first_year <= year && year <= i.last_year;
  const chosen = Object.fromEntries(
    rankable.filter((i) => covers(i) && (weights[i.key] ?? 0) > 0).map((i) => [i.key, weights[i.key]]),
  );
  // Ask only once the sliders have settled.
  const request = useSettled(JSON.stringify({ chosen, year, regionId } satisfies Request));
  const asked = JSON.parse(request) as Request;
  const result = useLoad(
    () => (Object.keys(asked.chosen).length ? api.rank(asked.chosen, asked.year, asked.regionId) : null),
    [request],
  );
  const columns = Object.keys(asked.chosen);

  return (
    <section>
      <h2>Rank countries by what matters to you</h2>
      <p className="lead">
        Give each indicator an importance from 0 (ignore) to 5. A country gets 0 to 100 points per indicator: the
        share of ranked countries it is at least as good as. Its score is the average of its points, weighted by
        importance.
      </p>

      <div className="panel">
        <div className="row">
          <span className="field-label">Presets</span>
          {Object.entries(options.presets).map(([name, preset]) => (
            <button key={name} type="button" onClick={() => setWeights({ ...preset })}>
              {name}
            </button>
          ))}
          <button type="button" className="quiet" onClick={() => setWeights({})}>
            Clear
          </button>
        </div>
        <div className="sliders">
          {rankable.map((i) => (
            <label key={i.key} className={covers(i) ? "slider" : "slider off"}>
              <span className="slider-name">
                {i.label} <span className="hint">{i.higher_is_better ? "higher is better" : "lower is better"}</span>
              </span>
              <input
                type="range"
                min={0}
                max={5}
                step={1}
                value={weights[i.key] ?? 0}
                disabled={!covers(i)}
                onChange={(event) => setWeights({ ...weights, [i.key]: Number(event.target.value) })}
              />
              <span className="slider-value">{covers(i) ? weights[i.key] ?? 0 : `${i.first_year}–${i.last_year}`}</span>
            </label>
          ))}
        </div>
        <div className="row">
          <Field label="Year">
            <YearSelect value={year} onChange={setYear} />
          </Field>
          <Field label="Region" hint="Ranks stay world ranks">
            <RegionSelect regions={options.regions} value={regionId} onChange={setRegionId} />
          </Field>
        </div>
      </div>

      <Problem message={result.error} />
      {!columns.length && <p className="muted">Give at least one indicator an importance above 0.</p>}
      {result.data && columns.length > 0 && (
        <div className={result.loading ? "results stale" : "results"}>
          <p>
            <strong>{result.data.ranked.length}</strong> countries ranked; {result.data.not_ranked.length} lack data
            for a chosen indicator in {asked.year}. The score depends on your choices; it is not an official measure.
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th className="num">Rank</th>
                  <th>Country</th>
                  <th>Region</th>
                  <th className="num">Score</th>
                  {columns.map((key) => (
                    <th key={key} className="num">
                      {labels[key]}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.data.ranked.map((row) => (
                  <tr key={row.iso3}>
                    <td className="num">{row.rank}</td>
                    <td>{row.country}</td>
                    <td>{row.region}</td>
                    <td className="num strong">{fixed(row.score, 1)}</td>
                    {columns.map((key) => (
                      <td key={key} className="num">
                        {indicatorValue(key, row.details[key]?.value)}
                        <span className="sub">{fixed(row.details[key]?.points, 0)} points</span>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.data.not_ranked.length > 0 && (
            <details>
              <summary>Not ranked: {result.data.not_ranked.length} countries, and what they lack</summary>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Country</th>
                      <th>Region</th>
                      <th>No data for</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.data.not_ranked.map((row) => (
                      <tr key={row.iso3}>
                        <td>{row.country}</td>
                        <td>{row.region}</td>
                        <td>{row.missing.map((key) => labels[key] ?? key).join(", ")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          )}
        </div>
      )}
    </section>
  );
}
