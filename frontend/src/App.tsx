import { useEffect, useState, type ComponentType } from "react";
import { api, type Options } from "./api";
import { Problem } from "./components/Controls";
import { useLoad } from "./hooks";
import { Cities } from "./screens/Cities";
import { Compare } from "./screens/Compare";
import { Rank } from "./screens/Rank";
import { Search } from "./screens/Search";
import { Similar } from "./screens/Similar";
import { Trends } from "./screens/Trends";

const SCREENS: { id: string; title: string; screen: ComponentType<{ options: Options }> }[] = [
  { id: "rank", title: "Rank", screen: Rank },
  { id: "search", title: "Search", screen: Search },
  { id: "cities", title: "Cities", screen: Cities },
  { id: "compare", title: "Compare", screen: Compare },
  { id: "trends", title: "Trends", screen: Trends },
  { id: "similar", title: "Similar countries", screen: Similar },
];

/** The screen named in the address, such as #cities, so it can be bookmarked. */
const fromAddress = () => SCREENS.find((s) => `#${s.id}` === window.location.hash) ?? SCREENS[0];

export function App() {
  const [current, setCurrent] = useState(fromAddress);
  const options = useLoad(() => api.options(), []);

  useEffect(() => {
    const follow = () => {
      setCurrent(fromAddress());
      window.scrollTo(0, 0); // a new screen opens at its top
    };
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);

  const Screen = current.screen;
  return (
    <>
      <header className="top">
        <div className="wrap">
          <h1>WhereToLive</h1>
          <nav aria-label="Screens">
            {SCREENS.map((s) => (
              <a key={s.id} href={`#${s.id}`} aria-current={s.id === current.id ? "page" : undefined}>
                {s.title}
              </a>
            ))}
          </nav>
        </div>
      </header>
      <main className="wrap">
        <Problem message={options.error} />
        {!options.data && !options.error && <p className="muted">Loading…</p>}
        {options.data && <Screen options={options.data} />}
      </main>
      <footer className="wrap">
        Data: World Bank, World Happiness Report, WHO, the Climate Knowledge Portal, Numbeo through Kaggle, and
        GeoNames. A course project in data management.
      </footer>
    </>
  );
}
