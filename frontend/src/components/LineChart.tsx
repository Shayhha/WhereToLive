import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";

export type Series = {
  key: string;
  name: string;
  color: string; // a CSS colour, normally var(--series-n); it follows the thing, not its position
  points: { x: number; y: number | null }[];
};

type Props = {
  title: string; // shown above the chart, and its accessible name
  series: Series[];
  formatX: (x: number) => string;
  formatY: (y: number) => string;
  note?: (x: number) => string | null; // one more line in the tooltip
  height?: number;
};

const MARGIN = { top: 10, right: 12, bottom: 30, left: 64 };
const END_LABELS = 150; // room on the right for the name at the end of each line
const LABEL_GAP = 16; // end labels closer than this would collide, so then the legend does the job

/** Round tick values, about `count` of them, covering min to max. */
export function ticks(min: number, max: number, count = 4): number[] {
  if (min === max) [min, max] = [min - 1, max + 1];
  const raw = (max - min) / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const unit = raw / power;
  const step = (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 5 ? 5 : 10) * power;
  const values: number[] = [];
  for (let value = Math.floor(min / step) * step; value <= max + step * 0.999; value += step) {
    values.push(Number(value.toPrecision(12)));
  }
  return values;
}

/** A line chart with one axis, a legend, end labels and a crosshair tooltip. */
export function LineChart({ title, series, formatX, formatY, note, height = 260 }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [active, setActive] = useState<number | null>(null); // index into xs

  useEffect(() => {
    const element = box.current;
    if (!element) return;
    const observer = new ResizeObserver((entries) => setWidth(Math.floor(entries[0].contentRect.width)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const xs = useMemo(
    () => [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b),
    [series],
  );
  const ys = series.flatMap((s) => s.points.flatMap((p) => (p.y === null ? [] : [p.y])));

  const top = MARGIN.top;
  const bottom = height - MARGIN.bottom;
  const yTicks = ys.length ? ticks(Math.min(...ys), Math.max(...ys)) : [0, 1];
  const [y0, y1] = [yTicks[0], yTicks[yTicks.length - 1]];
  const sy = (y: number) => bottom - ((y - y0) / (y1 - y0 || 1)) * (bottom - top);

  // The name and last value at the end of each line, unless two labels would collide. Only then
  // is room kept for them at the right; otherwise the legend names the lines.
  const ends = series.flatMap((s) => {
    const last = s.points.filter((p) => p.y !== null).sort((a, b) => a.x - b.x).pop();
    return last && last.y !== null ? [{ series: s, x: last.x, y: last.y }] : [];
  });
  const heights = ends.map((e) => sy(e.y)).sort((a, b) => a - b);
  const endsFit = width >= 560 && heights.every((h, i) => i === 0 || h - heights[i - 1] >= LABEL_GAP);

  const left = MARGIN.left;
  const right = Math.max(left + 40, width - MARGIN.right - (endsFit ? END_LABELS : 0));
  const [x0, x1] = [xs[0] ?? 0, xs[xs.length - 1] ?? 1];
  const sx = (x: number) => (x0 === x1 ? (left + right) / 2 : left + ((x - x0) / (x1 - x0)) * (right - left));

  // One path per series, lifted wherever a value is missing.
  const path = (s: Series) => {
    let d = "";
    let drawing = false;
    for (const p of [...s.points].sort((a, b) => a.x - b.x)) {
      if (p.y === null) {
        drawing = false;
        continue;
      }
      d += `${drawing ? "L" : "M"}${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`;
      drawing = true;
    }
    return d;
  };

  const xEvery = Math.ceil(xs.length / Math.max(2, Math.floor((right - left) / 52)));
  const xLabels = xs.filter((_, i) => i % xEvery === 0);

  function pick(event: PointerEvent<SVGRectElement>) {
    const svg = event.currentTarget.ownerSVGElement;
    if (!svg) return;
    const px = event.clientX - svg.getBoundingClientRect().left;
    let best = 0;
    xs.forEach((x, i) => {
      if (Math.abs(sx(x) - px) < Math.abs(sx(xs[best]) - px)) best = i;
    });
    setActive(best);
  }

  function step(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const move = event.key === "ArrowLeft" ? -1 : 1;
    setActive((i) => Math.min(xs.length - 1, Math.max(0, (i ?? xs.length - 1) + move)));
  }

  const ax = active === null ? null : xs[active];
  const valueAt = (s: Series) => s.points.find((p) => p.x === ax)?.y ?? null;
  const tipOnLeft = ax !== null && sx(ax) > (left + right) / 2;
  const extra = ax === null ? null : note?.(ax);

  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      {series.length > 1 && (
        <ul className="legend">
          {series.map((s) => (
            <li key={s.key}>
              <span className="key" style={{ background: s.color }} />
              {s.name}
            </li>
          ))}
        </ul>
      )}
      <div className="plot" ref={box}>
        {!ys.length ? (
          <p className="muted">No data to draw.</p>
        ) : (
          <svg
            width={width}
            height={height}
            role="img"
            aria-label={title}
            tabIndex={0}
            onKeyDown={step}
            onFocus={() => setActive((i) => i ?? xs.length - 1)}
            onBlur={() => setActive(null)}
          >
            {yTicks.map((t) => (
              <g key={t}>
                <line className="grid" x1={left} x2={right} y1={sy(t)} y2={sy(t)} />
                <text className="tick" x={left - 8} y={sy(t)} dy="0.32em" textAnchor="end">
                  {formatY(t)}
                </text>
              </g>
            ))}
            <line className="axis" x1={left} x2={right} y1={bottom} y2={bottom} />
            {xLabels.map((x) => (
              <text key={x} className="tick" x={sx(x)} y={bottom + 20} textAnchor="middle">
                {formatX(x)}
              </text>
            ))}
            {/* Drawn last to first, so the first series, the one the chart is about, lies on top. */}
            {[...series].reverse().map((s) => (
              <path
                key={s.key}
                d={path(s)}
                fill="none"
                stroke={s.color}
                strokeWidth={2}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            ))}
            {endsFit &&
              ends.map((e) => (
                <g key={e.series.key}>
                  <circle className="ring" cx={sx(e.x)} cy={sy(e.y)} r={4} fill={e.series.color} />
                  <text className="end" x={sx(e.x) + 9} y={sy(e.y)} dy="0.32em">
                    {e.series.name} <tspan className="end-value">{formatY(e.y)}</tspan>
                  </text>
                </g>
              ))}
            {ax !== null && (
              <g pointerEvents="none">
                <line className="crosshair" x1={sx(ax)} x2={sx(ax)} y1={top} y2={bottom} />
                {series.map((s) => {
                  const y = valueAt(s);
                  return y === null ? null : (
                    <circle key={s.key} className="ring" cx={sx(ax)} cy={sy(y)} r={4} fill={s.color} />
                  );
                })}
              </g>
            )}
            <rect
              x={left}
              y={top}
              width={right - left}
              height={bottom - top}
              fill="transparent"
              onPointerMove={pick}
              onPointerLeave={() => setActive(null)}
            />
          </svg>
        )}
        {ax !== null && (
          <div className="tooltip" style={tipOnLeft ? { right: width - sx(ax) + 12, top } : { left: sx(ax) + 12, top }}>
            <div className="tip-title">{formatX(ax)}</div>
            {series.map((s) => {
              const y = valueAt(s);
              return y === null ? null : (
                <div key={s.key} className="tip-row">
                  <span className="key" style={{ background: s.color }} />
                  <strong>{formatY(y)}</strong>
                  <span className="muted">{s.name}</span>
                </div>
              );
            })}
            {extra && <div className="tip-note">{extra}</div>}
          </div>
        )}
      </div>
    </figure>
  );
}
