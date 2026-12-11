import { useState, type ChangeEvent } from "react";
import { api, type Options } from "../api";
import { Field, Problem, RegionSelect, YearSelect } from "../components/Controls";
import { MONTHS, fixed, indicatorValue } from "../format";
import { useLoad } from "../hooks";

type Filters = {
  region_id: string;
  min_happiness: string;
  min_gdp: string;
  min_life_expectancy: string;
  max_unemployment: string;
  max_homicide_rate: string;
  month: string;
  min_temp: string;
  max_temp: string;
  max_rain: string;
};

const NONE: Filters = {
  region_id: "",
  min_happiness: "",
  min_gdp: "",
  min_life_expectancy: "",
  max_unemployment: "",
  max_homicide_rate: "",
  month: "",
  min_temp: "",
  max_temp: "",
  max_rain: "",
};
// The screen opens with an example: safe, with a mild and dry January.
const EXAMPLE: Filters = { ...NONE, max_homicide_rate: "2", month: "1", min_temp: "10", max_temp: "20", max_rain: "60" };

export function Search({ options }: { options: Options }) {
  const [year, setYear] = useState(2022);
  const [filters, setFilters] = useState<Filters>(EXAMPLE);
  const [asked, setAsked] = useState({ year: 2022, ...EXAMPLE });
  const result = useLoad(() => api.search(asked), [asked]);

  const set = (key: keyof Filters) => (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setFilters({ ...filters, [key]: event.target.value });
  const number = (key: keyof Filters, label: string, hint?: string) => (
    <Field label={label} hint={hint}>
      <input type="number" inputMode="decimal" value={filters[key]} onChange={set(key)} />
    </Field>
  );

  return (
    <section>
      <h2>Search countries by their data and climate</h2>
      <p className="lead">Leave a filter empty to turn it off. A country without a value does not pass a filter on it.</p>

      <form
        className="panel"
        onSubmit={(event) => {
          event.preventDefault();
          setAsked({ year, ...filters });
        }}
      >
        <div className="row">
          <Field label="Year">
            <YearSelect value={year} onChange={setYear} />
          </Field>
          <Field label="Region">
            <RegionSelect
              regions={options.regions}
              value={filters.region_id ? Number(filters.region_id) : null}
              onChange={(id) => setFilters({ ...filters, region_id: id === null ? "" : String(id) })}
            />
          </Field>
          {number("min_happiness", "Happiness at least", "0 to 10")}
          {number("min_gdp", "GDP per person at least", "dollars")}
          {number("min_life_expectancy", "Life expectancy at least", "years")}
          {number("max_unemployment", "Unemployment at most", "%")}
          {number("max_homicide_rate", "Homicides at most", "per 100,000")}
        </div>
        <div className="row">
          <Field label="Climate in">
            <select value={filters.month} onChange={set("month")}>
              <option value="">The whole year</option>
              {MONTHS.map((name, i) => (
                <option key={name} value={i + 1}>
                  {name}
                </option>
              ))}
            </select>
          </Field>
          {number("min_temp", "Temperature at least", "°C")}
          {number("max_temp", "Temperature at most", "°C")}
          {number("max_rain", "Rain at most", "mm per month")}
          <div className="row-end">
            <button type="button" className="quiet" onClick={() => setFilters(NONE)}>
              Clear
            </button>
            <button type="submit" className="primary">
              Search
            </button>
          </div>
        </div>
      </form>

      <Problem message={result.error} />
      {result.data && (
        <div className={result.loading ? "results stale" : "results"}>
          <p>
            <strong>{result.data.length}</strong> countries. Climate is the average of the 10 years up to {asked.year}.
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Country</th>
                  <th>Region</th>
                  <th className="num">Happiness</th>
                  <th className="num">GDP per person</th>
                  <th className="num">Life expectancy</th>
                  <th className="num">Unemployment</th>
                  <th className="num">Homicides</th>
                  <th className="num">Temperature</th>
                  <th className="num">Rain</th>
                </tr>
              </thead>
              <tbody>
                {result.data.map((row) => (
                  <tr key={row.iso3}>
                    <td>{row.country}</td>
                    <td>{row.region}</td>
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
        </div>
      )}
    </section>
  );
}
