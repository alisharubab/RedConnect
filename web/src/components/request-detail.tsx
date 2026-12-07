"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type AdminDetail, type Urgency } from "@/lib/api";
import { formatClock, formatWhen } from "@/lib/format";
import { BagMeter, BloodTile, Button, Notice, Skeleton, StatusChip, UrgencyChip, cx } from "./ui";

const MapView = dynamic(() => import("./map-view").then((m) => m.MapView), {
  ssr: false,
  loading: () => <Skeleton className="h-80" />,
});

const FLAG_TEXT: Record<string, string> = {
  payment_mention: "Message mentions money for blood",
  unknown_hospital: "Hospital is not on the list",
  unrealistic_units: "Unusually many bags",
  possible_duplicate: "Possible duplicate of another open request",
  frequent_requester: "Many requests from this number today",
};

const OFFER_TEXT: Record<string, string> = {
  sent: "Waiting for reply",
  accepted: "Accepted",
  declined: "Declined",
  expired: "No reply in time",
  cancelled: "Released, thanked",
  donated: "Donated",
  no_show: "Did not come",
  undeliverable: "Could not be reached",
  excluded: "Excluded by coordinator",
};

function Breakdown({ c }: { c: AdminDetail["candidates"][number] }) {
  const names: Record<string, string> = { dist: "Distance", rel: "Reliability", exact: "Group match", rest: "Rested", speed: "Reply speed" };
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-0.5 text-caption text-ink-2 tnum">
      {Object.entries(c.components).map(([k, v]) => (
        <div key={k} className="contents">
          <dt>{names[k] ?? k}</dt>
          <dd>{v.toFixed(1)} points</dd>
        </div>
      ))}
    </dl>
  );
}

export function RequestDetail({ id }: { id: string }) {
  const [d, setD] = useState<AdminDetail | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmClose, setConfirmClose] = useState(false);

  const load = useCallback(() => api.get<AdminDetail>(`/admin/requests/${id}`).then(setD).catch(() => setError(true)), [id]);

  useEffect(() => {
    setD(null);
    setError(false);
    void load();
    const t = setInterval(load, 6000);
    return () => clearInterval(t);
  }, [id, load]);

  async function act(path: string, body: unknown = {}) {
    setBusy(true);
    setNotice(null);
    try {
      await api.post(`/admin/requests/${id}/${path}`, body);
      await load();
    } catch (e) {
      setNotice(e instanceof ApiError ? e.message : "That did not work. Try again.");
    } finally {
      setBusy(false);
      setConfirmClose(false);
    }
  }

  if (error) return <p className="rounded-panel bg-blood-tint px-4 py-3">Could not load this request.</p>;
  if (!d) return <Skeleton className="h-96" />;

  const hospitalPoint = d.lat != null && d.lng != null ? [{ lat: d.lat, lng: d.lng, kind: "hospital" as const, label: d.hospital ?? "Hospital" }] : [];

  return (
    <div className="space-y-8">
      <header className="flex items-start gap-4">
        <BloodTile group={d.blood_group} size={72} />
        <div className="min-w-0">
          <h2 className="text-h5" dir="auto">
            {d.hospital}
          </h2>
          <p className="text-ink-2">{[d.area, d.city].filter(Boolean).join(", ")}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <StatusChip status={d.status} />
            <UrgencyChip urgency={d.urgency} />
          </div>
          <p className="mt-2 text-caption text-ink-2" dir="auto">
            {d.urgency_reason}
            {d.needed_by ? `. Needed ${formatWhen(d.needed_by, "en")}` : ""}
          </p>
        </div>
      </header>

      <BagMeter needed={d.units_needed} covered={d.units_covered} onTheWay={d.offers.filter((o) => o.status === "accepted").length} />

      <section aria-labelledby="actions">
        <h3 id="actions" className="text-h6">Actions</h3>
        {notice && <div className="mt-2"><Notice tone="error">{notice}</Notice></div>}
        {d.status === "pending_review" && (
          <p className="mt-2 rounded-control bg-amber-tint px-3 py-2">
            Held before any donor is asked. Risk {Math.round(d.risk_score * 100)} of 100: {d.risk_explanation}.
          </p>
        )}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {d.status === "pending_review" && (
            <Button variant="standard" busy={busy} onClick={() => void act("approve")}>Approve and ask donors</Button>
          )}
          {d.status === "open" && (
            <>
              <Button variant="outline" busy={busy} onClick={() => void act("escalate")}>Widen search now</Button>
              <Button variant="outline" busy={busy} onClick={() => void act("hold")}>Put on hold</Button>
              <Button variant="quiet" busy={busy} onClick={() => void act("tick")}>Run agent now</Button>
            </>
          )}
          {["open", "pending_review", "covered"].includes(d.status) && (
            <>
              <label className="flex items-center gap-2 text-ink-2">
                Urgency
                <select
                  className="min-h-10 rounded-control border border-line bg-surface px-2 text-ink"
                  value={d.urgency}
                  disabled={busy}
                  onChange={(e) => void act("urgency", { urgency: e.target.value as Urgency })}
                >
                  <option value="critical">Critical</option>
                  <option value="urgent">Urgent</option>
                  <option value="planned">Planned</option>
                </select>
              </label>
              <Button variant="quiet" busy={busy} onClick={() => setConfirmClose(true)}>Close request</Button>
            </>
          )}
        </div>
        {confirmClose && (
          <div role="alertdialog" aria-label="Close this request" className="mt-3 rounded-panel border border-line bg-surface p-4">
            <p>Close this request? Donors waiting for an answer will be thanked and released, and the requester is told.</p>
            <div className="mt-3 flex gap-2">
              <Button variant="standard" busy={busy} onClick={() => void act("close", { note: "Closed by coordinator" })}>Yes, close it</Button>
              <Button variant="outline" onClick={() => setConfirmClose(false)} autoFocus>Keep it open</Button>
            </div>
          </div>
        )}
      </section>

      {d.flag_items.length > 0 && (
        <section aria-labelledby="flags">
          <h3 id="flags" className="text-h6">Needs a look</h3>
          <ul className="mt-2 space-y-1">
            {d.flag_items.map((f) => (
              <li key={f.id} className="rounded-control bg-amber-tint px-3 py-2">
                {FLAG_TEXT[f.type] ?? f.type}
              </li>
            ))}
          </ul>
        </section>
      )}

      {d.patient && (d.patient.name || d.patient.age != null || d.patient.condition || d.patient.attendant_phone) && (
        <section aria-labelledby="patient">
          <h3 id="patient" className="text-h6">Patient card</h3>
          <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
            {d.patient.name && (<><dt className="text-ink-2">Name</dt><dd dir="auto">{d.patient.name}</dd></>)}
            {d.patient.age != null && (<><dt className="text-ink-2">Age</dt><dd className="tnum">{d.patient.age}</dd></>)}
            {d.patient.condition && (<><dt className="text-ink-2">Case</dt><dd dir="auto">{d.patient.condition}</dd></>)}
            {d.patient.attendant_phone && (<><dt className="text-ink-2">Attendant</dt><dd dir="ltr" className="tnum">{d.patient.attendant_phone}</dd></>)}
          </dl>
          <p className="mt-2 text-caption text-ink-2">Donors see this only after they accept.</p>
        </section>
      )}

      <section aria-labelledby="msg">
        <h3 id="msg" className="text-h6">Original message</h3>
        <p dir="auto" className="mt-2 whitespace-pre-wrap rounded-control bg-sunken px-3.5 py-3">{d.raw_text}</p>
      </section>

      <section aria-labelledby="where">
        <h3 id="where" className="text-h6">Search area</h3>
        <p className="mb-2 mt-1 text-ink-2">
          Wave plan: {d.wave_plan.map((w, i) => `${i + 1}: ${w.n} donors within ${w.radius_km} km`).join(". ")}.
        </p>
        {d.lat != null && d.lng != null && (
          <MapView center={[d.lat, d.lng]} points={hospitalPoint} radiusKm={d.wave_plan.at(-1)?.radius_km} />
        )}
      </section>

      <section aria-labelledby="asked">
        <h3 id="asked" className="text-h6">Donors asked</h3>
        {d.offers.length === 0 ? (
          <p className="mt-2 text-ink-2">No donor has been asked yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-line rounded-panel border border-line bg-surface">
            {d.offers.map((o) => (
              <li key={o.id} className="flex flex-wrap items-center gap-3 px-3 py-3 sm:px-4">
                {o.blood_group && <BloodTile group={o.blood_group} size={28} />}
                <div className="min-w-0 flex-1">
                  <p className="font-medium" dir="auto">
                    {o.name}
                    {o.sample && <span className="ms-2 text-caption font-normal text-ink-2">Sample</span>}
                  </p>
                  <p className="text-caption text-ink-2">
                    Wave {o.wave}. {OFFER_TEXT[o.status] ?? o.status}
                    {o.eta_minutes != null ? `, about ${o.eta_minutes} min away` : ""}
                    {o.decline_reason ? ` (${o.decline_reason.replace("_", " ")})` : ""}
                    {o.phone ? <>. <span dir="ltr" className="tnum">{o.phone}</span></> : ""}
                  </p>
                </div>
                {o.status === "sent" && (
                  <Button variant="quiet" busy={busy} onClick={() => void api.post(`/admin/requests/${id}/donors/exclude`, { donor_id: o.donor_id }).then(load)}>
                    Stop asking
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="ranked">
        <h3 id="ranked" className="text-h6">Ranked donors</h3>
        <p className="mt-1 text-ink-2">
          {d.candidates.length} eligible donors not yet asked. Phone numbers stay hidden until a donor accepts.
        </p>
        {d.candidates.length === 0 ? (
          <p className="mt-3 rounded-panel bg-sunken px-4 py-3">No eligible donor is within the search radius yet.</p>
        ) : (
          <ol className="mt-3 divide-y divide-line rounded-panel border border-line bg-surface">
            {d.candidates.map((c) => (
              <li key={c.donor_id} className="px-3 py-3 sm:px-4">
                <div className="flex items-center gap-3">
                  <span className="w-6 shrink-0 text-ink-2 tnum">{c.rank}</span>
                  <BloodTile group={c.blood_group} size={44} />
                  <div className="min-w-0 flex-1">
                    <p className="font-medium" dir="auto">
                      {c.name}
                      {c.sample && <span className="ms-2 text-caption font-normal text-ink-2">Sample</span>}
                    </p>
                    <p className="text-caption text-ink-2">
                      {c.area ?? "Area not set"}. {c.distance_km.toFixed(1)} km. Wave {c.wave ?? "later"}. <span dir="ltr">{c.phone}</span>
                    </p>
                  </div>
                  <span className="text-h6 font-semibold tnum">{Math.round(c.score)}</span>
                  {d.status === "open" && (
                    <Button variant="outline" busy={busy} onClick={() => void act("donors/add", { donor_id: c.donor_id })}>
                      Ask now
                    </Button>
                  )}
                </div>
                <p className="mt-1 ps-9 text-ink-2 sm:ps-[4.5rem]">{c.reason}</p>
                <button
                  type="button"
                  className={cx("mt-1 ps-9 text-caption text-link underline sm:ps-[4.5rem]")}
                  aria-expanded={open === c.donor_id}
                  onClick={() => setOpen(open === c.donor_id ? null : c.donor_id)}
                >
                  {open === c.donor_id ? "Hide score breakdown" : "Show score breakdown"}
                </button>
                {open === c.donor_id && (
                  <div className="mt-1 ps-9 sm:ps-[4.5rem]">
                    <Breakdown c={c} />
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}
      </section>

      <section aria-labelledby="activity">
        <h3 id="activity" className="text-h6">Activity</h3>
        <ol className="mt-3 space-y-3">
          {[...d.timeline].reverse().map((e, i) => (
            <li key={i} className="flex gap-4">
              <span className="w-20 shrink-0 text-ink-2 tnum">{formatClock(e.ts)}</span>
              <span>
                {e.message}
                {e.actor === "agent" || e.actor === "system" ? <span className="ms-2 text-caption text-ink-2">Automatic</span> : null}
                {e.rationale && <span className="block text-caption text-ink-2">Why: {e.rationale}</span>}
              </span>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
