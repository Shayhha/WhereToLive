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
