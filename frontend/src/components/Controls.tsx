import type { ReactNode } from "react";
import type { Country, Region } from "../api";

export const YEARS = Array.from({ length: 35 }, (_, i) => 2024 - i); // 2024 down to 1990

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="field">
      <span className="field-label">
        {label}
        {hint && <span className="hint"> {hint}</span>}
      </span>
      {children}
    </label>
  );
}

export function YearSelect({ value, onChange }: { value: number; onChange: (year: number) => void }) {
  return (
    <select value={value} onChange={(event) => onChange(Number(event.target.value))}>
      {YEARS.map((year) => (
        <option key={year} value={year}>
          {year}
        </option>
      ))}
    </select>
  );
}

export function RegionSelect(props: { regions: Region[]; value: number | null; onChange: (id: number | null) => void }) {
  return (
    <select
      value={props.value ?? ""}
      onChange={(event) => props.onChange(event.target.value ? Number(event.target.value) : null)}
    >
      <option value="">All regions</option>
      {props.regions.map((region) => (
        <option key={region.region_id} value={region.region_id}>
          {region.name}
        </option>
      ))}
    </select>
  );
}

export function CountrySelect(props: {
  countries: Country[];
  value: string;
  onChange: (iso3: string) => void;
  empty?: string; // the text of a first, empty choice
  label?: (country: Country) => string;
}) {
  return (
    <select value={props.value} onChange={(event) => props.onChange(event.target.value)}>
      {props.empty !== undefined && <option value="">{props.empty}</option>}
      {props.countries.map((country) => (
        <option key={country.iso3} value={country.iso3}>
          {props.label ? props.label(country) : country.country}
        </option>
      ))}
    </select>
  );
}

/** An error from the API, with a label so the colour never carries the meaning alone. */
export function Problem({ message }: { message: string | null }) {
  return message ? (
    <p className="problem" role="alert">
      <strong>Error:</strong> {message}
    </p>
  ) : null;
}
