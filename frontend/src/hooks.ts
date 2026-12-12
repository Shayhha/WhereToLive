import { useEffect, useState, type DependencyList } from "react";

export type Loaded<T> = { data: T | null; error: string | null; loading: boolean };

/**
 * Run load() whenever deps change. While a new answer is on its way, the old one stays, so the
 * screen does not jump; it is shown faded. load() may return null: then there is nothing to ask.
 */
export function useLoad<T>(load: () => Promise<T> | null, deps: DependencyList): Loaded<T> {
  const [state, setState] = useState<Loaded<T>>({ data: null, error: null, loading: false });
  useEffect(() => {
    const promise = load();
    if (!promise) {
      setState({ data: null, error: null, loading: false });
      return;
    }
    let current = true;
    setState((previous) => ({ ...previous, loading: true, error: null }));
    promise.then(
      (data) => current && setState({ data, error: null, loading: false }),
      (error: Error) => current && setState((previous) => ({ ...previous, error: error.message, loading: false })),
    );
    return () => {
      current = false; // a newer request replaced this one
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return state;
}

/** value, but only once it has stopped changing for `wait` ms, as when a slider is dragged. */
export function useSettled<T>(value: T, wait = 250): T {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), wait);
    return () => clearTimeout(timer);
  }, [value, wait]);
  return settled;
}

export type SortOrder<K extends string> = { key: K; descending: boolean };

/**
 * Rows sorted by one column, as in a spreadsheet: click a header to sort by it, click again to
 * turn the order around. Empty values always go last.
 */
export function useSort<T, K extends string>(rows: T[], first: SortOrder<K>, value: (row: T, key: K) => unknown) {
  const [order, setOrder] = useState(first);
  const sorted = [...rows].sort((a, b) => {
    const x = value(a, order.key);
    const y = value(b, order.key);
    if (x === null || x === undefined) return y === null || y === undefined ? 0 : 1;
    if (y === null || y === undefined) return -1;
    const difference = typeof x === "string" ? x.localeCompare(String(y)) : Number(x) - Number(y);
    return order.descending ? -difference : difference;
  });
  const sortBy = (key: K, descendingFirst = true) =>
    setOrder(order.key === key ? { key, descending: !order.descending } : { key, descending: descendingFirst });
  return { sorted, order, sortBy };
}
