"use client";

import { useEffect, useMemo, useState } from "react";
import { RequestDetail } from "@/components/request-detail";
import { BagMeter, BloodTile, Skeleton, StatusChip, UrgencyChip, cx } from "@/components/ui";
import { api, type AdminRow } from "@/lib/api";
import { formatWhen } from "@/lib/format";

const GROUPS = [
  { key: "pending_review", title: "Needs review" },
  { key: "open", title: "Open" },
  { key: "covered", title: "Covered" },
] as const;

export default function AdminBoard() {
  const [rows, setRows] = useState<AdminRow[] | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    const load = () => api.get<{ requests: AdminRow[] }>("/admin/requests").then((r) => setRows(r.requests)).catch(() => setRows([]));
    void load();
    const id = setInterval(load, 10_000);
    return () => clearInterval(id);
  }, []);

  const counts = useMemo(() => {
    const r = rows ?? [];
    return {
      open: r.filter((x) => x.status === "open").length,
      review: r.filter((x) => x.status === "pending_review").length,
      covered: r.filter((x) => x.status === "covered").length,
    };
  }, [rows]);

  return (
    <div className="grid min-h-dvh grid-cols-1 xl:grid-cols-[minmax(0,1fr)_28rem]">
      <section className="min-w-0 p-4 sm:p-6" aria-labelledby="board">
        <h1 id="board" className="text-h4">Board</h1>
        <p className="mt-1 text-ink-2">
          {counts.open} open, {counts.covered} covered, {counts.review} need review.
        </p>

        {rows === null && <Skeleton className="mt-6 h-48" />}
        {rows?.length === 0 && <p className="mt-6 rounded-panel bg-sunken px-4 py-3">No requests yet. They appear here as soon as someone confirms one.</p>}

        {GROUPS.map((g) => {
          const list = (rows ?? []).filter((r) => r.status === g.key);
          if (!list.length) return null;
          return (
            <div key={g.key} className="mt-8">
              <h2 className="text-h6">{g.title}</h2>
              <ul className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2 2xl:grid-cols-3">
                {list.map((r) => (
                  <li key={r.id}>
                    <button
                      type="button"
                      onClick={() => setSelected(r.id)}
                      aria-pressed={selected === r.id}
                      className={cx(
                        "w-full rounded-panel border bg-surface p-4 text-start hover:bg-paper",
                        selected === r.id ? "border-ink ring-1 ring-ink" : "border-line",
                      )}
                    >
                      <div className="flex gap-3">
                        <BloodTile group={r.blood_group} size={44} />
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-medium" dir="auto">{r.hospital}</p>
                          <p className="text-caption text-ink-2">
                            {r.needed_by ? `Needed ${formatWhen(r.needed_by, "en")}` : "No time given"}
                            {r.sample ? ". Sample" : ""}
                          </p>
                          <div className="mt-1.5 flex flex-wrap gap-2">
                            <UrgencyChip urgency={r.urgency} />
                            <StatusChip status={r.status} />
                          </div>
                        </div>
                      </div>
                      <div className="mt-3">
                        <BagMeter needed={r.units_needed} covered={r.units_covered} onTheWay={r.on_the_way ?? 0} />
                      </div>
                      {r.flags.length > 0 && <p className="mt-2 text-caption text-amber">{r.flags.length} flag{r.flags.length > 1 ? "s" : ""}</p>}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </section>

      <aside className="border-t border-line bg-surface p-4 sm:p-6 xl:border-s xl:border-t-0" aria-label="Request detail">
        {selected ? (
          <RequestDetail id={selected} />
        ) : (
          <p className="text-ink-2">Choose a request to see what was understood, the ranked donors and the activity.</p>
        )}
      </aside>
    </div>
  );
}
