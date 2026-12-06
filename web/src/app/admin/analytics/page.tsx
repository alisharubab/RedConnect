"use client";

import { useEffect, useState } from "react";
import { AreaBars, ChartFrame, DataTable, DotStrip, ForecastChart, SampleTag, ShortageGrid, SupplyDemandBars } from "@/components/charts";
import { BloodTile, Notice, Skeleton, cx } from "@/components/ui";
import { api, GROUPS, type AnalyticsOverview, type DemandForecast, type Group } from "@/lib/api";

export default function AnalyticsPage() {
  const [o, setO] = useState<AnalyticsOverview | null>(null);
  const [failed, setFailed] = useState(false);
  const [group, setGroup] = useState<Group | null>(null);
  const [hospital, setHospital] = useState<string>("");
  const [fc, setFc] = useState<DemandForecast | null>(null);

  useEffect(() => {
    const load = () =>
      api.get<AnalyticsOverview>("/admin/analytics/overview").then(setO).catch(() => setFailed(true));
    void load();
    const id = setInterval(load, 30_000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const q = new URLSearchParams();
    if (group) q.set("group", group);
    if (hospital) q.set("area", hospital);
    api.get<DemandForecast>(`/admin/analytics/forecast?${q}`).then(setFc).catch(() => setFc(null));
  }, [group, hospital]);

  if (failed) return <div className="p-6"><Notice tone="error">The numbers could not be loaded. Reload the page.</Notice></div>;
  if (!o) {
    return (
      <div className="space-y-4 p-6">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-24" />
        <Skeleton className="h-80" />
      </div>
    );
  }

  const h = o.headline;
  // the scarcest group is the one with the fewest available donors per bag requested (no demand counts as one bag)
  const scarcest = [...o.supply_demand].sort(
    (a, b) => a.available / Math.max(1, a.units_requested) - b.available / Math.max(1, b.units_requested) || a.available - b.available,
  )[0];
  const grp = group ? `${group} blood` : "blood across all groups";

  return (
    <div className="mx-auto max-w-5xl p-4 pb-24 sm:p-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-h4">Analytics</h1>
        {o.sample && <SampleTag>Includes sample data</SampleTag>}
      </div>
      <p className="mt-2 max-w-3xl text-body">
        {h.open_requests} open {h.open_requests === 1 ? "request" : "requests"}, {h.covered_today} covered today.{" "}
        {h.median_first_accept_min !== null && (
          <>
            A donor accepts after a median of <b className="tnum">{h.median_first_accept_min} min</b>.{" "}
          </>
        )}
        {h.median_covered_min !== null && (
          <>
            A request is covered after a median of <b className="tnum">{h.median_covered_min} min</b>.{" "}
          </>
        )}
        {h.acceptance_rate === null ? (
          "No offers have gone out yet. "
        ) : (
          <>
            <b className="tnum">{Math.round(h.acceptance_rate * 100)} percent</b> of {h.offers_sent} offers were accepted.{" "}
          </>
        )}
        <b className="tnum">{h.donors_available}</b> of {h.donors} donors can be asked today.
      </p>
      {o.sample && (
        <p className="mt-2 text-caption text-ink-2">
          The donors and sample requests in this build are synthetic (seed data). Request timings come from real activity on this server.
        </p>
      )}

      <ChartFrame
        id="supply"
        title={`${scarcest?.group ?? "A group"} is the scarcest group right now`}
        note={`Eligible donors today against bags requested in the last ${o.window_days} days.`}
        chart={<SupplyDemandBars rows={o.supply_demand} />}
        table={
          <DataTable
            head={["Blood group", "Donors available", "Donors registered", "Bags requested"]}
            rows={o.supply_demand.map((r) => [r.group, r.available, o.donors_by_group.find((g) => g.group === r.group)?.total ?? 0, r.units_requested])}
          />
        }
      />

      <ChartFrame
        id="grid"
        title="Where donors are short"
        note="Available donors by area and blood group. We want at least a small bench in every cell, and more where bags were requested recently."
        chart={
          <div>
            <ShortageGrid areas={o.grid.areas} groups={o.grid.groups} cells={o.grid.cells} />
            {o.recommendations.length > 0 && (
              <div className="mt-6 border-t border-line pt-4">
                <h3 className="text-h6">What to do</h3>
                <ul className="mt-2 list-disc space-y-1 ps-5">
                  {o.recommendations.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
                <p className="mt-2 text-caption text-ink-2">Worked out from the grid above: the number wanted in each cell minus the donors available.</p>
              </div>
            )}
          </div>
        }
        table={
          <DataTable
            head={["Area", "Blood group", "Available", "Wanted", "Bags requested"]}
            rows={o.grid.cells.filter((c) => c.level > 0).map((c) => [c.area, c.group, c.donors, c.target, c.units])}
          />
        }
      />

      <ChartFrame
        id="cover"
        title={h.median_covered_min === null ? "No request has been covered yet" : `Requests are covered in a median of ${h.median_covered_min} minutes`}
        note="One dot per covered request, by urgency. The line is the median."
        chart={
          o.time_to_covered.points.length === 0 ? (
            <p className="text-ink-2">Dots appear here as requests are covered. Run the demo flow to see the first ones.</p>
          ) : (
            <DotStrip points={o.time_to_covered.points} medians={o.time_to_covered.median_by_urgency} />
          )
        }
        table={<DataTable head={["Request", "Urgency", "Minutes to covered"]} rows={o.time_to_covered.points.map((p) => [p.code, p.urgency, p.minutes])} />}
      />

      <ChartFrame
        id="areas"
        title="Donors by area"
        note="Registered donors, and how many of them can be asked today."
        chart={<AreaBars rows={o.donors_by_area} />}
        table={<DataTable head={["Area", "Available", "Registered"]} rows={o.donors_by_area.map((a) => [a.area, a.available, a.total])} />}
      />

      <ChartFrame
        id="forecast"
        sample
        title={fc ? `About ${Math.round(fc.expected_total)} bags of ${grp} expected in the next 14 days` : "Demand forecast"}
        note="A simple model: the recent daily level times a weekday pattern, with an 80 percent range. It runs on synthetic history, not real demand."
        chart={
          <div>
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <div role="radiogroup" aria-label="Blood group" className="flex flex-wrap gap-1.5">
                {[null, ...GROUPS].map((g) => (
                  <button
                    key={g ?? "all"}
                    type="button"
                    role="radio"
                    aria-checked={group === g}
                    aria-label={g ?? "All groups"}
                    onClick={() => setGroup(g)}
                    className={cx(
                      "flex min-h-11 min-w-11 items-center justify-center rounded-control border px-1",
                      group === g ? "border-ink ring-2 ring-ink" : "border-line hover:bg-sunken",
                    )}
                  >
                    {g ? <BloodTile group={g} size={28} className="pointer-events-none" /> : <span className="px-2 font-medium">All</span>}
                  </button>
                ))}
              </div>
              <label className="flex items-center gap-2 text-ink-2">
                Hospital
                <select
                  value={hospital}
                  onChange={(e) => setHospital(e.target.value)}
                  className="min-h-11 rounded-control border border-line bg-surface px-3 text-ink"
                >
                  <option value="">All hospitals</option>
                  {(fc?.hospitals ?? []).map((x) => (
                    <option key={x} value={x}>
                      {x}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {fc && fc.forecast.length > 0 ? <ForecastChart data={fc} /> : <p className="text-ink-2">No history yet. Run the seed to load the sample history.</p>}
          </div>
        }
        table={
          fc ? (
            <DataTable
              head={["Date", "Expected bags", "Low", "High"]}
              rows={fc.forecast.map((d) => [d.date, d.expected, d.low, d.high])}
            />
          ) : (
            <p className="text-ink-2">No data.</p>
          )
        }
      />
    </div>
  );
}
