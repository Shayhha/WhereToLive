import { useState } from "react";
import { api, type CityRow, type Options } from "../api";
import { CountrySelect, Field, Problem, SortHeader } from "../components/Controls";
import { money } from "../format";
import { useLoad, useSettled, useSort } from "../hooks";

const RENTS = [300, 500, 800, 1200, 2000];

type Column = "city" | "country" | "rent_center" | "rent_outside" | "salary" | "utilities" | "internet" | "meal" | "transport_ticket" | "left_over";

export function Cities({ options }: { options: Options }) {
  const [maxRent, setMaxRent] = useState("800");
  const [iso3, setIso3] = useState("");
  const [onlyEnough, setOnlyEnough] = useState(false);
  const [name, setName] = useState("");
  const request = useSettled(JSON.stringify({ max_rent: maxRent, iso3, only_enough_data: onlyEnough, name }), 300);
  const result = useLoad(() => api.cities(JSON.parse(request)), [request]);
  const { sorted, order, sortBy } = useSort<CityRow, Column>(
    result.data ?? [],
    { key: "left_over", descending: true },
    (row, key) => row[key],
  );

  const withCities = options.countries.filter((c) => c.cities > 0);
  const header = (column: Column, label: string, numeric = true) => (
    <SortHeader label={label} column={column} order={order} onSort={sortBy} numeric={numeric} ascendingFirst={!numeric} />
  );

  return (
    <section>
      <div className="hero small">
        <h2>Find a city you can afford.</h2>
        <p>Monthly prices in US dollars, from 2022. <strong>Left over</strong> is the average salary after tax, minus
        rent in the centre, utilities and internet.</p>
      </div>

      <div className="panel row">
        <Field label="Search by city name">
          <input type="search" placeholder="Any city" value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Field label="Country">
          <CountrySelect
            countries={withCities}
            value={iso3}
            onChange={setIso3}
            empty="All countries"
            label={(c) => `${c.country} (${c.cities})`}
          />
        </Field>
        <Field label="Rent in the centre">
          <select value={maxRent} onChange={(e) => setMaxRent(e.target.value)}>
            <option value="">Any rent</option>
            {RENTS.map((rent) => (
              <option key={rent} value={rent}>
                Up to ${rent.toLocaleString("en-US")} a month
              </option>
            ))}
          </select>
        </Field>
        <label className="check">
          <input type="checkbox" checked={onlyEnough} onChange={(e) => setOnlyEnough(e.target.checked)} />
          Only reliable prices (many people reported them)
        </label>
      </div>

      <Problem message={result.error} />
      {result.data && (
        <div className={result.loading ? "results stale" : "results"}>
          <p>
            <strong>{result.data.length}</strong> {result.data.length === 1 ? "city" : "cities"}
            {result.data.length === 100 && ": the 100 with the most left over. Narrow the search to see others"}.
            Click a column to sort by it.
          </p>
          {result.data.length === 0 ? (
            <p className="empty">No city matches. Try a higher rent or another country.</p>
          ) : (
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {header("city", "City", false)}
                    {header("country", "Country", false)}
                    {header("left_over", "Left over")}
                    {header("salary", "Salary")}
                    {header("rent_center", "Rent, centre")}
                    {header("rent_outside", "Rent, outside")}
                    {header("utilities", "Utilities")}
                    {header("internet", "Internet")}
                    {header("meal", "Meal")}
                    {header("transport_ticket", "Bus ticket")}
                  </tr>
                </thead>
                <tbody>
                  {sorted.map((row) => (
                    <tr key={row.city_id}>
                      <td>
                        {row.city}
                        {!row.enough_data && <span className="tag" title="Few people reported prices here">few reports</span>}
                        {row.part_of && <span className="sub">part of {row.part_of}</span>}
                      </td>
                      <td>{row.country}</td>
                      <td className="num strong">{money(row.left_over)}</td>
                      <td className="num">{money(row.salary)}</td>
                      <td className="num">{money(row.rent_center)}</td>
                      <td className="num">{money(row.rent_outside)}</td>
                      <td className="num">{money(row.utilities)}</td>
                      <td className="num">{money(row.internet)}</td>
                      <td className="num">{money(row.meal)}</td>
                      <td className="num">{money(row.transport_ticket)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
