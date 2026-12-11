import { useState } from "react";
import { api, type Options } from "../api";
import { CountrySelect, Field, Problem } from "../components/Controls";
import { money } from "../format";
import { useLoad, useSettled } from "../hooks";

export function Cities({ options }: { options: Options }) {
  const [maxRent, setMaxRent] = useState("800");
  const [iso3, setIso3] = useState("");
  const [onlyEnough, setOnlyEnough] = useState(false);
  const request = useSettled(JSON.stringify({ max_rent: maxRent, iso3, only_enough_data: onlyEnough }), 300);
  const result = useLoad(() => api.cities(JSON.parse(request)), [request]);

  const withCities = options.countries.filter((c) => c.cities > 0);
  const without = options.countries.length - withCities.length;

  return (
    <section>
      <h2>Find a city you can afford</h2>
      <p className="lead">
        Prices from 2022, in US dollars per month. What is left is the average salary after rent in the centre,
        utilities and internet.
      </p>

      <div className="panel row">
        <Field label="Rent in the centre at most" hint="dollars per month">
          <input type="number" inputMode="decimal" value={maxRent} onChange={(event) => setMaxRent(event.target.value)} />
        </Field>
        <Field label="Country" hint={`${without} countries have no city prices`}>
          <CountrySelect
            countries={withCities}
            value={iso3}
            onChange={setIso3}
            empty="All countries"
            label={(c) => `${c.country} (${c.cities})`}
          />
        </Field>
        <label className="check">
          <input type="checkbox" checked={onlyEnough} onChange={(event) => setOnlyEnough(event.target.checked)} />
          Only cities where enough people reported prices
        </label>
      </div>

      <Problem message={result.error} />
      {result.data && (
        <div className={result.loading ? "results stale" : "results"}>
          <p>
            <strong>{result.data.length}</strong> cities{result.data.length === 100 ? " (at most 100 are shown)" : ""}, the
            most left over first.
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>City</th>
                  <th>Country</th>
                  <th className="num">Rent, centre</th>
                  <th className="num">Rent, outside</th>
                  <th className="num">Salary</th>
                  <th className="num">Utilities</th>
                  <th className="num">Internet</th>
                  <th className="num">Meal</th>
                  <th className="num">Ticket</th>
                  <th className="num">Left over</th>
                  <th>Reports</th>
                </tr>
              </thead>
              <tbody>
                {result.data.map((row) => (
                  <tr key={row.city_id}>
                    <td>
                      {row.city}
                      {row.part_of && <span className="sub">part of {row.part_of}</span>}
                    </td>
                    <td>{row.country}</td>
                    <td className="num">{money(row.rent_center)}</td>
                    <td className="num">{money(row.rent_outside)}</td>
                    <td className="num">{money(row.salary)}</td>
                    <td className="num">{money(row.utilities)}</td>
                    <td className="num">{money(row.internet)}</td>
                    <td className="num">{money(row.meal)}</td>
                    <td className="num">{money(row.transport_ticket)}</td>
                    <td className="num strong">{money(row.left_over)}</td>
                    <td>{row.enough_data ? "many" : "few"}</td>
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
