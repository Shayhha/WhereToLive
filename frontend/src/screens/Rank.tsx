import { useState } from "react";
import { api, type Indicator, type Options, type Ranked } from "../api";
import { Field, Problem, RegionSelect, Segmented, YearSelect } from "../components/Controls";
import { fixed, indicatorValue, ordinal } from "../format";
import { useLoad, useSettled } from "../hooks";

type Request = { chosen: Record<string, number>; year: number; regionId: number | null };

const ABOUT_PRESETS: Record<string, string> = {
  Balanced: "A bit of everything: happiness, freedom, income, health, safety and jobs",
  Family: "Safety, health care, schools and clean air",
  Career: "Income, jobs and stable prices",
};

const IMPORTANCE = [
  { value: 1, text: "1", title: "A little" },
  { value: 2, text: "2", title: "Somewhat" },
  { value: 3, text: "3", title: "Important" },
  { value: 4, text: "4", title: "Very important" },
  { value: 5, text: "5", title: "The most important" },
];

export function Rank({ options }: { options: Options }) {
  const rankable = options.indicators.filter((i) => i.higher_is_better !== null);
  const byKey = Object.fromEntries(options.indicators.map((i) => [i.key, i]));
  const [weights, setWeights] = useState<Record<string, number>>({ ...options.presets.Balanced });
  const [year, setYear] = useState(2023);
  const [regionId, setRegionId] = useState<number | null>(null);

  const covers = (i: Indicator) => i.first_year <= year && year <= i.last_year;
  const inUse = rankable.filter((i) => (weights[i.key] ?? 0) > 0);
  const canAdd = rankable.filter((i) => !weights[i.key] && covers(i));
  const chosen = Object.fromEntries(inUse.filter(covers).map((i) => [i.key, weights[i.key]]));
  const preset = Object.entries(options.presets).find(
    ([, p]) => JSON.stringify(Object.entries(p).sort()) === JSON.stringify(Object.entries(chosen).sort()),
  )?.[0];

  // Ask only once the choices have settled.
  const request = useSettled(JSON.stringify({ chosen, year, regionId } satisfies Request));
  const asked = JSON.parse(request) as Request;
  const result = useLoad(
    () => (Object.keys(asked.chosen).length ? api.rank(asked.chosen, asked.year, asked.regionId) : null),
    [request],
  );
  const columns = Object.keys(asked.chosen);
  const setWeight = (key: string, value: number) => setWeights({ ...weights, [key]: value });

  return (
    <section>
      <h2>Rank countries by what matters to you</h2>
      <p className="lead">Start from a ready-made profile, then add, remove or adjust what matters to you.</p>

      <div className="panel">
        <h3 className="step">1. Start from a profile</h3>
        <div className="cards">
          {Object.entries(options.presets).map(([name, values]) => (
            <button
              key={name}
              type="button"
              className="card"
              aria-pressed={preset === name}
              onClick={() => setWeights({ ...values })}
            >
              <strong>{name}</strong>
              <span>{ABOUT_PRESETS[name] ?? ""}</span>
            </button>
          ))}
        </div>

        <h3 className="step">2. How much does each one matter?</h3>
        <p className="hint">1 = a little, 5 = the most important.</p>
        <ul className="choices">
          {inUse.map((i) => (
            <li key={i.key} className={covers(i) ? undefined : "off"}>
              <span className="choice-name">
                {i.label}
                <span className="hint">
                  {covers(i)
                    ? i.higher_is_better
                      ? "higher is better"
                      : "lower is better"
                    : `no data in ${year}, only ${i.first_year}–${i.last_year}`}
                </span>
              </span>
              <Segmented
                label={`Importance of ${i.label}`}
                value={weights[i.key]}
                choices={IMPORTANCE}
                onChange={(value) => setWeight(i.key, value)}
              />
              <button type="button" className="quiet" aria-label={`Remove ${i.label}`} onClick={() => setWeight(i.key, 0)}>
                Remove
              </button>
            </li>
          ))}
        </ul>
        <div className="row">
          <Field label="Add something that matters">
            <select value="" onChange={(event) => event.target.value && setWeight(event.target.value, 3)}>
              <option value="">Choose…</option>
              {canAdd.map((i) => (
                <option key={i.key} value={i.key}>
                  {i.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Year">
            <YearSelect value={year} onChange={setYear} />
          </Field>
          <Field label="Region">
            <RegionSelect regions={options.regions} value={regionId} onChange={setRegionId} />
          </Field>
        </div>
      </div>

      <Problem message={result.error} />
      {!columns.length && <p className="muted">Choose at least one thing that matters to you.</p>}
      {result.data && columns.length > 0 && (
        <div className={result.loading ? "results stale" : "results"}>
          <div className="explain">
            <strong>How the score works.</strong> On each indicator, the best country gets 100 and the worst gets 0;
            the others fall in between by their place in the order. A country's score is the average of these,
            counting each indicator as much as it matters to you. The score compares countries; it is not an
            official measure.
          </div>
          <p>
            <strong>{result.data.ranked.length}</strong> countries ranked for {asked.year}
            {regionId !== null && " (shown: one region; places are among all countries)"}.
            {result.data.ranked.some((r) => r.missing) && " A country with no data for one indicator is scored on the others, and marked."}
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th className="num">Rank</th>
                  <th>Country</th>
                  <th>Score</th>
                  {columns.map((key) => (
                    <th key={key} className="num">
                      {byKey[key].label}
                      <span className="sub">{byKey[key].unit}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.data.ranked.map((row) => (
                  <RankRow key={row.iso3} row={row} columns={columns} />
                ))}
              </tbody>
            </table>
          </div>
          {result.data.not_ranked.length > 0 && (
            <details>
              <summary>
                {result.data.not_ranked.length} countries not ranked: they have no data for two or more of your
                choices
              </summary>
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
                        <td>{row.missing.map((key) => byKey[key]?.label ?? key).join(", ")}</td>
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

function RankRow({ row, columns }: { row: Ranked; columns: string[] }) {
  return (
    <tr>
      <td className="num">{row.rank}</td>
      <td>
        {row.country}
        <span className="sub">{row.region}</span>
      </td>
      <td>
        <div className="score">
          <span className="score-number">{fixed(row.score, 1)}</span>
          <span className="bar" aria-hidden="true">
            <span style={{ width: `${row.score}%` }} />
          </span>
        </div>
      </td>
      {columns.map((key) => {
        const one = row.details[key];
        return (
          <td key={key} className="num">
            {one ? (
              <>
                {indicatorValue(key, one.value)}
                <span className="sub">
                  {ordinal(one.place)} of {one.of}
                </span>
              </>
            ) : (
              <span className="no-data" title="Not counted in this country's score">
                No data
              </span>
            )}
          </td>
        );
      })}
    </tr>
  );
}
