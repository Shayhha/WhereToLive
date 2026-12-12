import { useState } from "react";
import { api, type Options } from "../api";
import { CountrySelect, Field, Problem, YearSelect } from "../components/Controls";
import { fixed, indicatorValue } from "../format";
import { useLoad } from "../hooks";

export function Similar({ options }: { options: Options }) {
  const [iso3, setIso3] = useState("ISR");
  const [year, setYear] = useState(2022);
  const result = useLoad(() => api.similar(iso3, year), [iso3, year]);
  const name = options.countries.find((c) => c.iso3 === iso3)?.country ?? iso3;

  return (
    <section>
      <div className="hero small">
        <h2>Find countries like this one.</h2>
        <p>The 5 countries closest to it in income, life expectancy, unemployment and internet use. The four are put
        on the same scale first, so dollars do not outweigh years. The smaller the difference, the more alike.</p>
      </div>

      <div className="panel row">
        <Field label="Country">
          <CountrySelect countries={options.countries} value={iso3} onChange={setIso3} />
        </Field>
        <Field label="Year">
          <YearSelect value={year} onChange={setYear} />
        </Field>
      </div>

      <Problem message={result.error} />
      {result.data && result.data.length === 0 && (
        <p className="muted">
          {name} lacks one of the four values in {year}, so it cannot be compared.
        </p>
      )}
      {result.data && result.data.length > 0 && (
        <div className={result.loading ? "results stale" : "results"}>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Most like {name}</th>
                  <th>How alike</th>
                  <th className="num">GDP per person</th>
                  <th className="num">Life expectancy</th>
                  <th className="num">Unemployment</th>
                  <th className="num">Internet users</th>
                </tr>
              </thead>
              <tbody>
                {result.data.map((row) => (
                  <tr key={row.iso3}>
                    <td>{row.country}</td>
                    <td>
                      <strong>{alike(row.distance)}</strong>
                      <span className="sub">difference {fixed(row.distance, 2)}</span>
                    </td>
                    <td className="num">{indicatorValue("gdp_per_person", row.gdp_per_person)}</td>
                    <td className="num">{indicatorValue("life_expectancy", row.life_expectancy)}</td>
                    <td className="num">{indicatorValue("unemployment", row.unemployment)}</td>
                    <td className="num">{indicatorValue("internet_users", row.internet_users)}</td>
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

/** Words for the difference, in standard deviations: below 0.5 the four values are all close. */
function alike(distance: number): string {
  if (distance < 0.5) return "Very alike";
  if (distance < 1) return "Alike";
  return "Somewhat alike";
}
