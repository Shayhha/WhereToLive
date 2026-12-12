// What the API answers, and one function per endpoint. The API is backend/app.py.

export type Indicator = {
  key: string;
  label: string;
  unit: string;
  higher_is_better: boolean | null; // null: shown, but never ranked
  first_year: number;
  last_year: number;
};
export type Country = { iso3: string; country: string; region_id: number; region: string; cities: number };
export type Region = { region_id: number; name: string };
export type Options = {
  indicators: Indicator[];
  presets: Record<string, Record<string, number>>;
  regions: Region[];
  countries: Country[];
};

export type Ranked = {
  rank: number;
  iso3: string;
  country: string;
  region: string;
  score: number; // 0 to 100: the average of the indicator scores, weighted by importance
  // per chosen indicator: its value, its score (100 for the best country, 0 for the worst),
  // and its place among the countries that have it
  details: Record<string, { value: number; score: number; place: number; of: number }>;
  missing: string[] | null; // a chosen indicator this country has no data for
};
export type NotRanked = { iso3: string; country: string; region: string; missing: string[] };
export type RankResult = { ranked: Ranked[]; not_ranked: NotRanked[] };

export type SearchRow = {
  iso3: string;
  country: string;
  region: string;
  happiness: number | null;
  gdp_per_person: number | null;
  life_expectancy: number | null;
  unemployment: number | null;
  homicide_rate: number | null;
  temperature: number;
  rainfall: number;
};

export type CityRow = {
  city_id: number;
  city: string;
  part_of: string | null;
  country: string;
  rent_center: number | null;
  rent_outside: number | null;
  salary: number | null;
  utilities: number | null;
  internet: number | null;
  meal: number | null;
  transport_ticket: number | null;
  left_over: number | null;
  enough_data: boolean;
};

export type CompareRow = {
  indicator: string;
  iso3: string;
  country: string;
  value: number | null;
  region_average: number | null;
  countries_in_average: number | null;
};
export type ClimateRow = { iso3: string; country: string; month: number; temperature: number; rainfall: number };
export type CompareResult = { indicators: CompareRow[]; climate: ClimateRow[] };

export type TrendRow = { year: number; value: number | null; region_average: number; countries_in_average: number };
export type LeaderRow = { year: number; iso3: string; country: string; value: number };
export type TrendResult = { years: TrendRow[]; leaders: LeaderRow[] };

export type SimilarRow = {
  iso3: string;
  country: string;
  distance: number;
  gdp_per_person: number;
  life_expectancy: number;
  unemployment: number;
  internet_users: number;
};

type Value = string | number | boolean | null | undefined;
export type Params = Record<string, Value | string[]>;

/** path?key=value&..., leaving out empty values. A list becomes key=a&key=b. */
function withQuery(path: string, params: Params): string {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== null && item !== undefined && item !== "") query.append(key, String(item));
    }
  }
  const text = query.toString();
  return text ? `${path}?${text}` : path;
}

/** The JSON of an answer, or an error with the API's own message. */
async function read<T>(response: Response): Promise<T> {
  if (response.ok) return (await response.json()) as T;
  let message = `${response.status} ${response.statusText}`;
  try {
    const body = await response.json();
    if (typeof body.detail === "string") message = body.detail;
    else if (Array.isArray(body.detail)) message = body.detail.map((d: { msg: string }) => d.msg).join("; ");
  } catch {
    // the answer was not JSON; keep the status line
  }
  throw new Error(message);
}

const get = <T,>(path: string, params: Params = {}) => fetch(withQuery(path, params)).then((r) => read<T>(r));

export const api = {
  options: () => get<Options>("/api/options"),
  rank: (weights: Record<string, number>, year: number, region_id: number | null) =>
    fetch("/api/rank", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weights, year, region_id }),
    }).then((r) => read<RankResult>(r)),
  search: (params: Params) => get<SearchRow[]>("/api/search", params),
  cities: (params: Params) => get<CityRow[]>("/api/cities", params),
  compare: (countries: string[], year: number) => get<CompareResult>("/api/compare", { countries, year }),
  trends: (iso3: string, indicator: string) => get<TrendResult>("/api/trends", { iso3, indicator }),
  similar: (iso3: string, year: number) => get<SimilarRow[]>("/api/similar", { iso3, year }),
};
