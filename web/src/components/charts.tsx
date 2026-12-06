"use client";

// Charts for the coordinator analytics page (UI/UX section 11). Plain SVG and HTML, no chart library.
// Every chart: a finding as its title, values printed on the marks, a legend when there are two series,
// a tooltip on hover and on keyboard focus, and a "Show as table" toggle that is also the text alternative.

import { useEffect, useRef, useState, type ReactNode } from "react";
import { BloodTile, cx } from "@/components/ui";
import type { DemandForecast, GridCell, Group, Urgency } from "@/lib/api";

// ---------------------------------------------------------------- shared

function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T | null>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.floor(e?.contentRect.width ?? 0)));
    ro.observe(el);
    setW(Math.floor(el.getBoundingClientRect().width));
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

export function SampleTag({ children = "Sample data" }: { children?: ReactNode }) {
  return <span className="inline-block rounded-control bg-amber-tint px-2 py-0.5 text-caption font-semibold text-amber">{children}</span>;
}

/** Title that states the finding, optional sample label, the chart, and the table toggle. */
export function ChartFrame({
  id,
  title,
  note,
  sample,
  chart,
  table,
}: {
  id: string;
  title: string;
  note?: string;
  sample?: boolean;
  chart: ReactNode;
  table: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <section className="mt-10" aria-labelledby={id}>
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0">
          <h2 id={id} className="text-h5">
            {title}
          </h2>
          {note && <p className="mt-1 text-ink-2">{note}</p>}
        </div>
        <div className="flex items-center gap-3">
          {sample && <SampleTag />}
          <button
            type="button"
            aria-pressed={asTable}
            onClick={() => setAsTable((v) => !v)}
            className="min-h-10 rounded-control border border-line bg-surface px-3 font-medium hover:bg-sunken"
          >
            {asTable ? "Show chart" : "Show as table"}
          </button>
        </div>
      </div>
      <div className="mt-4 rounded-panel border border-line bg-surface p-4 sm:p-5">{asTable ? table : chart}</div>
    </section>
  );
}

export function DataTable({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-start">
        <thead>
          <tr className="border-b border-line text-ink-2">
            {head.map((h) => (
              <th key={h} scope="col" className="px-2 py-2 text-start font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line last:border-0">
              {r.map((c, j) => (
                <td key={j} className="tnum px-2 py-2">
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Legend({ items }: { items: { label: string; className: string }[] }) {
  return (
    <ul className="mb-4 flex flex-wrap gap-x-5 gap-y-1 text-ink-2">
      {items.map((i) => (
        <li key={i.label} className="flex items-center gap-2">
          <span aria-hidden className={cx("inline-block h-3 w-3 shrink-0 rounded-[3px]", i.className)} />
          {i.label}
        </li>
      ))}
    </ul>
  );
}

// ---------------------------------------------------------------- supply versus demand: paired horizontal bars

export function SupplyDemandBars({ rows }: { rows: { group: Group; available: number; units_requested: number }[] }) {
  const max = Math.max(1, ...rows.flatMap((r) => [r.available, r.units_requested]));
  const [active, setActive] = useState<Group | null>(null);
  return (
    <div>
      <Legend
        items={[
          { label: "Donors available today", className: "bg-ink-2" },
          { label: "Bags requested, last 14 days", className: "bg-blood" },
        ]}
      />
      <ul className="space-y-3">
        {rows.map((r) => (
          <li
            key={r.group}
            tabIndex={0}
            onMouseEnter={() => setActive(r.group)}
            onMouseLeave={() => setActive(null)}
            onFocus={() => setActive(r.group)}
            onBlur={() => setActive(null)}
            aria-label={`${r.group}: ${r.available} donors available, ${r.units_requested} bags requested`}
            className={cx("grid grid-cols-[2.75rem_minmax(0,1fr)] items-center gap-3 rounded-control p-1", active === r.group && "bg-paper")}
          >
            <BloodTile group={r.group} size={44} />
            <div className="space-y-1.5">
              {[
                { v: r.available, bar: "bg-ink-2" },
                { v: r.units_requested, bar: "bg-blood" },
              ].map((b, i) => (
                <div key={i} className="flex items-center gap-2">
                  <div className={cx("h-3 shrink-0 rounded-e-[4px]", b.bar)} style={{ width: `calc((100% - 2.5rem) * ${b.v / max})`, minWidth: b.v ? 4 : 0 }} />
                  <span className="tnum font-medium">{b.v}</span>
                </div>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------- shortage grid

// One hue (blood) at five steps. The number is always printed, so colour is never the only signal.
const STEP_BG = [
  "var(--color-surface)",
  "color-mix(in srgb, var(--color-blood) 12%, white)",
  "color-mix(in srgb, var(--color-blood) 28%, white)",
  "color-mix(in srgb, var(--color-blood) 48%, white)",
  "color-mix(in srgb, var(--color-blood) 80%, white)",
];

export function ShortageGrid({ areas, groups, cells }: { areas: string[]; groups: Group[]; cells: GridCell[] }) {
  const by = new Map(cells.map((c) => [`${c.area}|${c.group}`, c]));
  const [tip, setTip] = useState<GridCell | null>(null);
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full border-separate border-spacing-1 text-center">
          <caption className="sr-only">Available donors by area and blood group. Darker cells are further below the number wanted.</caption>
          <thead>
            <tr>
              <th scope="col" className="sticky start-0 bg-surface pe-2 text-start font-medium text-ink-2">
                Area
              </th>
              {groups.map((g) => (
                <th key={g} scope="col" className="px-0.5 pb-1">
                  <BloodTile group={g} size={28} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {areas.map((a) => (
              <tr key={a}>
                <th scope="row" className="sticky start-0 whitespace-nowrap bg-surface pe-2 text-start font-medium">
                  {a}
                </th>
                {groups.map((g) => {
                  const c = by.get(`${a}|${g}`);
                  if (!c) return <td key={g} />;
                  return (
                    <td
                      key={g}
                      tabIndex={0}
                      onMouseEnter={() => setTip(c)}
                      onMouseLeave={() => setTip(null)}
                      onFocus={() => setTip(c)}
                      onBlur={() => setTip(null)}
                      aria-label={`${a}, ${g}: ${c.donors} available, ${c.target} wanted`}
                      className={cx("tnum h-10 min-w-10 rounded-tile font-semibold", c.level >= 4 ? "text-white" : "text-ink")}
                      style={{ background: STEP_BG[c.level] }}
                    >
                      {c.donors}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 min-h-6 text-ink-2" aria-live="polite">
        {tip
          ? `${tip.area}, ${tip.group}: ${tip.donors} available, ${tip.target} wanted${tip.units ? ` (${tip.units} bags requested in the last 14 days)` : ""}.`
          : "Hover or focus a cell for the detail."}
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-2 text-ink-2">
        <span>Number wanted met</span>
        {STEP_BG.map((bg, i) => (
          <span key={i} aria-hidden className="inline-block h-4 w-8 rounded-[3px] border border-line" style={{ background: bg }} />
        ))}
        <span>Nobody available</span>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- time to covered: dot strip by urgency

const URGENCIES: { key: Urgency; label: string }[] = [
  { key: "critical", label: "Critical" },
  { key: "urgent", label: "Urgent" },
  { key: "planned", label: "Planned" },
];

export function DotStrip({
  points,
  medians,
}: {
  points: { code: string; urgency: Urgency; minutes: number }[];
  medians: Record<Urgency, number | null>;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [tip, setTip] = useState<string | null>(null);
  const max = Math.max(8, Math.ceil(Math.max(...points.map((p) => p.minutes)) / 4) * 4);
  const rowH = 52;
  const pad = 16;
  const left = 76;
  const right = 16;
  const plotW = Math.max(40, width - left - right);
  const x = (m: number) => left + (m / max) * plotW;
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(f * max));
  const h = pad + rowH * URGENCIES.length + 46;
  return (
    <div ref={ref}>
      {width > 0 && (
        <svg width={width} height={h} role="img" aria-label="Minutes from confirmed to covered, one dot per request, by urgency">
          <g transform={`translate(0,${pad})`}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={0} y2={rowH * 3} className="stroke-line" />
              <text x={x(t)} y={rowH * 3 + 18} textAnchor="middle" className="tnum fill-ink-2 text-[12px]">
                {t}
              </text>
            </g>
          ))}
          {URGENCIES.map((u, i) => {
            const cy = i * rowH + rowH / 2;
            const med = medians[u.key];
            return (
              <g key={u.key}>
                <text x={0} y={cy + 4} className="fill-ink text-[13px] font-medium">
                  {u.label}
                </text>
                <line x1={left} x2={left + plotW} y1={cy} y2={cy} className="stroke-line" />
                {med !== null && (
                  <g>
                    <line x1={x(med)} x2={x(med)} y1={cy - 18} y2={cy + 18} className="stroke-ink" strokeWidth={2} />
                    <text x={med > max * 0.7 ? x(med) - 5 : x(med) + 5} y={cy - 20} textAnchor={med > max * 0.7 ? "end" : "start"} className="tnum fill-ink text-[12px] font-medium">
                      median {med}
                    </text>
                  </g>
                )}
                {points
                  .filter((p) => p.urgency === u.key)
                  .map((p) => (
                    <circle
                      key={p.code}
                      cx={x(p.minutes)}
                      cy={cy}
                      r={6}
                      tabIndex={0}
                      aria-label={`${p.code}: covered in ${p.minutes} minutes`}
                      onMouseEnter={() => setTip(`${p.code}: covered in ${p.minutes} min`)}
                      onMouseLeave={() => setTip(null)}
                      onFocus={() => setTip(`${p.code}: covered in ${p.minutes} min`)}
                      onBlur={() => setTip(null)}
                      className="fill-blood stroke-surface"
                      strokeWidth={2}
                    />
                  ))}
              </g>
            );
          })}
          <text x={left + plotW} y={rowH * 3 + 38} textAnchor="end" className="fill-ink-2 text-[12px]">
            minutes from confirmed to covered
          </text>
          </g>
        </svg>
      )}
      <p className="mt-2 min-h-6 text-ink-2" aria-live="polite">
        {tip ?? "Hover or focus a dot for the request."}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------- donors by area: simple labelled bars

export function AreaBars({ rows }: { rows: { area: string; total: number; available: number }[] }) {
  const max = Math.max(1, ...rows.map((r) => r.total));
  return (
    <div>
      <Legend
        items={[
          { label: "Available today", className: "bg-ink-2" },
          { label: "Registered", className: "bg-line" },
        ]}
      />
      <ul className="space-y-2">
        {rows.map((r) => (
          <li key={r.area} className="grid grid-cols-[7.5rem_minmax(0,1fr)] items-center gap-3 sm:grid-cols-[10rem_minmax(0,1fr)]">
            <span className="truncate font-medium">{r.area}</span>
            <div className="flex items-center gap-2">
              <div className="relative h-3 min-w-0 flex-1">
                <div className="absolute inset-y-0 start-0 rounded-e-[4px] bg-line" style={{ width: `${(r.total / max) * 100}%` }} />
                <div className="absolute inset-y-0 start-0 rounded-e-[4px] bg-ink-2" style={{ width: `${(r.available / max) * 100}%` }} />
              </div>
              <span className="tnum w-24 shrink-0 whitespace-nowrap text-end font-medium">
                {r.available} of {r.total}
              </span>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------- demand forecast: line with a thin band

const dayFmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const fmtDay = (iso: string) => dayFmt.format(new Date(`${iso}T00:00:00`));

export function ForecastChart({ data }: { data: DemandForecast }) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [idx, setIdx] = useState<number | null>(null);
  const hist = data.history;
  const fc = data.forecast;
  const n = hist.length + fc.length;
  const height = width < 520 ? 240 : 300;
  const m = { l: 36, r: 12, t: 12, b: 28 };
  const plotW = Math.max(40, width - m.l - m.r);
  const plotH = height - m.t - m.b;
  const top = Math.max(2, Math.ceil(Math.max(...hist.map((h) => h.units), ...fc.map((f) => f.high)) / 2) * 2);
  const x = (i: number) => m.l + (n <= 1 ? 0 : (i / (n - 1)) * plotW);
  const y = (v: number) => m.t + plotH - (v / top) * plotH;
  const histPath = hist.map((h, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(h.units).toFixed(1)}`).join("");
  const off = hist.length;
  const fcPath = fc.map((f, i) => `${i ? "L" : "M"}${x(off + i).toFixed(1)},${y(f.expected).toFixed(1)}`).join("");
  const band =
    fc.map((f, i) => `${i ? "L" : "M"}${x(off + i).toFixed(1)},${y(f.high).toFixed(1)}`).join("") +
    [...fc].reverse().map((f, i) => `L${x(off + fc.length - 1 - i).toFixed(1)},${y(f.low).toFixed(1)}`).join("") +
    "Z";
  const yTicks = [0, 0.5, 1].map((f) => Math.round(f * top));
  const labelIdx = [0, Math.floor(off / 2), off - 1, off + fc.length - 1].filter((v, i, a) => a.indexOf(v) === i);
  const at = idx === null ? null : idx < off ? { date: hist[idx]!.date, text: `${hist[idx]!.units} bags requested` } : (() => {
    const f = fc[idx - off]!;
    return { date: f.date, text: `about ${f.expected.toFixed(1)} bags, range ${f.low.toFixed(1)} to ${f.high.toFixed(1)}` };
  })();

  function onKey(e: React.KeyboardEvent) {
    if (e.key === "ArrowRight") setIdx((i) => Math.min(n - 1, (i ?? off - 1) + 1));
    else if (e.key === "ArrowLeft") setIdx((i) => Math.max(0, (i ?? off) - 1));
    else if (e.key === "Escape") setIdx(null);
    else return;
    e.preventDefault();
  }

  return (
    <div ref={ref}>
      <Legend
        items={[
          { label: "Last 28 days (sample)", className: "bg-ink-2" },
          { label: "Next 14 days, expected with an 80 percent range", className: "bg-blood" },
        ]}
      />
      {width > 0 && (
        <svg
          width={width}
          height={height}
          tabIndex={0}
          role="img"
          aria-label={`Daily bags requested, last 28 days and a 14 day forecast. Sample data. Use the left and right arrow keys to read each day.`}
          onKeyDown={onKey}
          onBlur={() => setIdx(null)}
          onMouseLeave={() => setIdx(null)}
          onMouseMove={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            const i = Math.round(((e.clientX - r.left - m.l) / plotW) * (n - 1));
            setIdx(Math.max(0, Math.min(n - 1, i)));
          }}
          className="touch-pan-y outline-offset-2"
        >
          {yTicks.map((t) => (
            <g key={t}>
              <line x1={m.l} x2={m.l + plotW} y1={y(t)} y2={y(t)} className="stroke-line" />
              <text x={m.l - 6} y={y(t) + 4} textAnchor="end" className="tnum fill-ink-2 text-[12px]">
                {t}
              </text>
            </g>
          ))}
          <line x1={x(off - 0.5)} x2={x(off - 0.5)} y1={m.t} y2={m.t + plotH} className="stroke-line" strokeDasharray="3 4" />
          <path d={band} className="fill-blood" fillOpacity={0.14} />
          <path d={histPath} fill="none" className="stroke-ink-2" strokeWidth={2} strokeLinejoin="round" />
          <path d={fcPath} fill="none" className="stroke-blood" strokeWidth={2} strokeLinejoin="round" />
          {labelIdx.map((i) => (
            <text key={i} x={x(i)} y={height - 8} textAnchor={i === 0 ? "start" : i === n - 1 ? "end" : "middle"} className="tnum fill-ink-2 text-[12px]">
              {fmtDay(i < off ? hist[i]!.date : fc[i - off]!.date)}
            </text>
          ))}
          {idx !== null && (
            <g>
              <line x1={x(idx)} x2={x(idx)} y1={m.t} y2={m.t + plotH} className="stroke-ink" />
              <circle
                cx={x(idx)}
                cy={y(idx < off ? hist[idx]!.units : fc[idx - off]!.expected)}
                r={5}
                className={idx < off ? "fill-ink-2 stroke-surface" : "fill-blood stroke-surface"}
                strokeWidth={2}
              />
            </g>
          )}
        </svg>
      )}
      <p className="mt-2 min-h-6 tnum text-ink-2" aria-live="polite">
        {at ? `${fmtDay(at.date)}: ${at.text}.` : "Move over the chart, or use the arrow keys, to read a day."}
      </p>
    </div>
  );
}
