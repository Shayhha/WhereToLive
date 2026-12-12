// How numbers are shown on the screens.

const whole = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const one = new Intl.NumberFormat("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const two = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 });

export const NO_DATA = "–";

// Survey answers are shares from 0 to 1; they read better as percentages.
const SHARES = new Set(["social_support", "freedom", "corruption"]);
const PERCENT = new Set(["unemployment", "inflation", "secondary_enrolment", "internet_users"]);

export function indicatorValue(key: string, value: number | null | undefined): string {
  if (value === null || value === undefined) return NO_DATA;
  if (SHARES.has(key)) return `${whole.format(value * 100)}%`;
  if (PERCENT.has(key)) return `${one.format(value)}%`;
  switch (key) {
    case "gdp_per_person":
      return `$${whole.format(value)}`;
    case "population":
      return compact.format(value);
    case "happiness":
    case "physicians":
      return two.format(value);
    default:
      return one.format(value);
  }
}

/** Prices in US dollars: cents for small amounts such as a ticket, none for rents. */
export function money(value: number | null | undefined): string {
  if (value === null || value === undefined) return NO_DATA;
  return Math.abs(value) < 100 ? `$${two.format(value)}` : `$${whole.format(value)}`;
}

export const fixed = (value: number | null | undefined, digits: 0 | 1 | 2 = 1): string =>
  value === null || value === undefined ? NO_DATA : [whole, one, two][digits].format(value);

export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const ordinalRules = new Intl.PluralRules("en-US", { type: "ordinal" });
const SUFFIX: Record<string, string> = { one: "st", two: "nd", few: "rd", other: "th" };
/** 1st, 2nd, 3rd, 4th... */
export const ordinal = (n: number): string => `${n}${SUFFIX[ordinalRules.select(n)]}`;
