import { useState } from "react";
import { api, type Indicator, type Options, type Ranked } from "../api";
import { Problem, RegionSelect, Segmented, YearSelect } from "../components/Controls";
import { ImportancePill, ScoreBar, ScoreRing } from "../components/Score";
import { fixed, indicatorValue, ordinal } from "../format";
import { useLoad, useSettled } from "../hooks";

type Request = { chosen: Record<string, number>; year: number; regionId: number | null };
type View = "cards" | "table";

const ABOUT_PRESETS: Record<string, string> = {
  Balanced: "A bit of everything: happiness, freedom, income, health, safety and jobs.",
  Family: "Safety, health care, schools and clean air.",
  Career: "Income, jobs and stable prices.",
};

export function Rank({ options }: { options: Options }) {
  const rankable = options.indicators.filter((i) => i.higher_is_better !== null);
  const byKey = Object.fromEntries(options.indicators.map((i) => [i.key, i]));
  const [weights, setWeights] = useState<Record<string, number>>({ ...options.presets.Balanced });
  const [year, setYear] = useState(2023);
  const [regionId, setRegionId] = useState<number | null>(null);
  const [view, setView] = useState<View>("cards");

  const covers = (i: Indicator) => i.first_year <= year && year <= i.last_year;
  const inUse = rankable.filter((i) => (weights[i.key] ?? 0) > 0);
  const canAdd = rankable.filter((i) => !weights[i.key] && covers(i));
  const chosen = Object.fromEntries(inUse.filter(covers).map((i) => [i.key, weights[i.key]]));
  const same = (a: Record<string, number>, b: Record<string, number>) =>
    JSON.stringify(Object.entries(a).sort()) === JSON.stringify(Object.entries(b).sort());
  const positive = Object.fromEntries(Object.entries(weights).filter(([, v]) => v > 0));
  const preset = Object.entries(options.presets).find(([, p]) => same(p, positive))?.[0] ?? "Custom";
  const notCounted = inUse.filter((i) => !covers(i));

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
      <div className="hero">
        <h2>Find where you’d love to live.</h2>
        <p>
          {options.countries.length} countries, ranked by what matters to you. Public data from the World Bank, WHO and
          the World Happiness Report.
        </p>
      </div>

      <div className="center">
        <Segmented
          label="Profile"
          value={preset}
          choices={[...Object.keys(options.presets), "Custom"].map((name) => ({
            value: name,
            text: name,
            title: ABOUT_PRESETS[name] ?? "Your own choice",
          }))}
          onChange={(name) => name !== "Custom" && setWeights({ ...options.presets[name] })}
        />
        <p className="muted small">{ABOUT_PRESETS[preset] ?? "Your own choice of what matters."}</p>
      </div>

      <div className="weights">
        {inUse.map((i) => (
          <ImportancePill
            key={i.key}
            label={i.label}
            value={weights[i.key]}
            note={covers(i) ? undefined : `No data in ${year}: only ${i.first_year}–${i.last_year}`}
            onChange={(value) => setWeight(i.key, value)}
            onRemove={() => setWeight(i.key, 0)}
          />
        ))}
        {canAdd.length > 0 && (
          <select
            className="pill add"
            aria-label="Add something that matters"
            value=""
            onChange={(event) => event.target.value && setWeight(event.target.value, 3)}
          >
            <option value="">+ Add</option>
            {canAdd.map((i) => (
              <option key={i.key} value={i.key}>
                {i.label}
              </option>
            ))}
          </select>
        )}
      </div>

      {notCounted.length > 0 && (
        <p className="notice center" role="status">
          Not counted for {year}, because there is no data that year:{" "}
          {notCounted.map((i) => `${i.label} (${i.first_year}–${i.last_year})`).join(", ")}.
        </p>
      )}

      <div className="weights">
        <label className="inline">
          Year <YearSelect value={year} onChange={setYear} />
        </label>
        <label className="inline">
          Region <RegionSelect regions={options.regions} value={regionId} onChange={setRegionId} />
        </label>
      </div>

      <p className="explain center">
        On every indicator the best country scores 100 and the worst 0. The total is their average, weighted by how
        much each one matters to you. It compares countries; it is not an official measure.
      </p>

      <Problem message={result.error} />
      {!columns.length && <p className="empty">Choose at least one thing that matters to you.</p>}
      {result.data && columns.length > 0 && (
        <div className={result.loading ? "results stale" : "results"}>
          <div className="results-head">
            <div>
              <h3>
                {result.data.ranked.length} countries ranked for {asked.year}
              </h3>
              <p className="muted small">
                {regionId !== null && "One region is shown; places count all countries. "}
                {result.data.ranked.some((r) => r.missing) &&
                  "A country with no data for one indicator is scored on the others."}
              </p>
            </div>
            <Segmented
              label="Show as"
              value={view}
              choices={[
                { value: "cards", text: "Cards" },
                { value: "table", text: "Table" },
              ]}
              onChange={setView}
            />
          </div>

          {view === "cards" ? (
            <div className="grid">
              {result.data.ranked.map((row) => (
                <RankCard key={row.iso3} row={row} columns={columns} labels={byKey} />
              ))}
            </div>
          ) : (
            <RankTable rows={result.data.ranked} columns={columns} labels={byKey} />
          )}

          {result.data.not_ranked.length > 0 && (
            <details>
              <summary>
                {result.data.not_ranked.length} countries not ranked: no data for two or more of your choices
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

type Labels = Record<string, Indicator>;

function RankCard({ row, columns, labels }: { row: Ranked; columns: string[]; labels: Labels }) {
  return (
    <article className="card rank-card">
      <div className="rank-top">
        <span className="rank-number">#{row.rank}</span>
        <div className="rank-name">
          <h4>{row.country}</h4>
          <span className="muted small">{row.region}</span>
        </div>
        <ScoreRing score={row.score} />
      </div>
      <ul className="metrics">
        {columns.map((key) => {
          const one = row.details[key];
          return (
            <li key={key}>
              <span>{labels[key].label}</span>
              {one ? (
                <span className="metric-value">
                  {indicatorValue(key, one.value)}
                  <span className="muted">
                    {" "}
                    {ordinal(one.place)} of {one.of}
                  </span>
                </span>
              ) : (
                <span className="no-data" title="Not counted in this country's score">
                  No data
                </span>
              )}
              <ScoreBar score={one ? one.score : null} />
            </li>
          );
        })}
      </ul>
    </article>
  );
}

function RankTable({ rows, columns, labels }: { rows: Ranked[]; columns: string[]; labels: Labels }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th className="num">Rank</th>
            <th>Country</th>
            <th className="num">Score</th>
            {columns.map((key) => (
              <th key={key} className="num">
                {labels[key].label}
                <span className="sub">{labels[key].unit}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.iso3}>
              <td className="num">{row.rank}</td>
              <td>
                {row.country}
                <span className="sub">{row.region}</span>
              </td>
              <td className="num strong">{fixed(row.score, 1)}</td>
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
                      <span className="no-data">No data</span>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
