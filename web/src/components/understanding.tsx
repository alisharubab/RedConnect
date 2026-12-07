"use client";

import { useMemo, useState } from "react";
import { api, type Hospital, type ShownGroup, type Understanding } from "@/lib/api";
import { formatWhen } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import { BloodTile, Button, TextInput, UrgencyChip, cx } from "./ui";

export interface Edits {
  blood_group?: ShownGroup;
  units?: number;
  hospital?: Hospital;
}

type FieldKey = "group" | "bags" | "hospital" | "needed";
// underline colours by field (UI/UX 6.4): the text stays ink, only the underline carries the colour
const UNDERLINE: Record<FieldKey, string> = {
  group: "#A81C2E",
  bags: "#2F5F9E",
  hospital: "#1F7A56",
  needed: "#9A5B00",
};

interface Seg {
  text: string;
  field?: FieldKey;
}

/** Split the sender's message into plain and underlined runs using the exact phrases the system used. */
export function segments(message: string, sources: [FieldKey, string | null | undefined][]): Seg[] {
  const hits: { start: number; end: number; field: FieldKey }[] = [];
  for (const [field, src] of sources) {
    if (!src) continue;
    let i = message.indexOf(src);
    if (i < 0) i = message.toLowerCase().indexOf(src.toLowerCase());
    if (i < 0) continue;
    const end = i + src.length;
    if (hits.some((h) => i < h.end && end > h.start)) continue; // overlapping phrase: keep the first
    hits.push({ start: i, end, field });
  }
  hits.sort((a, b) => a.start - b.start);
  const out: Seg[] = [];
  let at = 0;
  for (const h of hits) {
    if (h.start > at) out.push({ text: message.slice(at, h.start) });
    out.push({ text: message.slice(h.start, h.end), field: h.field });
    at = h.end;
  }
  if (at < message.length) out.push({ text: message.slice(at) });
  return out;
}

function Row({
  label,
  field,
  children,
  from,
  action,
}: {
  label: string;
  field: FieldKey;
  children: React.ReactNode;
  from?: string | null;
  action?: React.ReactNode;
}) {
  const { t } = useI18n();
  return (
    <div className="grid grid-cols-[7rem_1fr] items-baseline gap-x-3 gap-y-0.5 border-t border-line py-3 first:border-t-0 sm:grid-cols-[8rem_1fr_auto]">
      <dt className="font-medium text-ink-2">
        <span className="border-b-2 pb-0.5" style={{ borderColor: UNDERLINE[field] }}>
          {label}
        </span>
      </dt>
      <dd className="min-w-0">
        <div className="font-medium">{children}</div>
        {from && (
          <div className="text-caption text-ink-2">
            {t("req.from")} <q dir="auto">{from}</q>
          </div>
        )}
      </dd>
      {action && <div className="col-span-2 sm:col-span-1">{action}</div>}
    </div>
  );
}

export function UnderstandingPanel({
  u,
  message,
  edits,
  onEdit,
}: {
  u: Understanding;
  message: string;
  edits: Edits;
  onEdit: (e: Edits) => void;
}) {
  const { t, lang } = useI18n();
  const [picking, setPicking] = useState<"hospital" | "bags" | null>(null);

  const group = edits.blood_group ?? u.blood_group.value;
  const units = edits.units ?? u.units.value;
  const unitsAssumed = edits.units == null && u.units.assumed;
  const hospital = edits.hospital ?? u.hospital?.hospital ?? null;
  const hospitalName = hospital?.name ?? u.hospital_text.value;

  const segs = useMemo(
    () =>
      segments(message, [
        ["group", edits.blood_group ? null : u.blood_group.source],
        ["bags", edits.units ? null : u.units.source],
        ["hospital", edits.hospital ? null : u.hospital_text.source],
        ["needed", u.needed_by.source],
      ]),
    [message, u, edits],
  );
  const patientBits = [u.patient_name.value, u.patient_age.value != null ? String(u.patient_age.value) : null, u.patient_condition.value]
    .filter(Boolean)
    .join(", ");
  const notMentioned = [!u.patient_label.value ? t("req.patient") : null].filter(Boolean).join(", ");

  return (
    <section aria-labelledby="understood" className="rounded-panel border border-line bg-surface p-4 sm:p-5">
      <h2 id="understood" className="text-h5">
        {t("req.understood")}
      </h2>
      <div className="mt-3">
        <p className="text-caption text-ink-2">{t("req.yourMessage")}</p>
        <p dir="auto" className="mt-1 whitespace-pre-wrap rounded-control bg-sunken px-3.5 py-3 leading-loose">
          {segs.map((s, i) =>
            s.field ? (
              <span key={i} className="underline decoration-2 underline-offset-[6px]" style={{ textDecorationColor: UNDERLINE[s.field] }}>
                {s.text}
              </span>
            ) : (
              <span key={i}>{s.text}</span>
            ),
          )}
        </p>
      </div>

      {(patientBits || u.attendant_phone.value) && (
        <div className="mt-3 rounded-control bg-sunken px-3.5 py-3">
          <p className="text-caption text-ink-2">{t("req.patientUnderstood")}</p>
          <p dir="auto" className="mt-1">{patientBits}</p>
          {u.attendant_phone.value && <p dir="ltr" className="tnum mt-1">{u.attendant_phone.value}</p>}
          <p className="mt-1 text-caption text-ink-2">{t("req.patientNote")}</p>
        </div>
      )}

      <dl className="mt-3">
        <Row label={t("req.field.group")} field="group" from={edits.blood_group ? null : u.blood_group.source}>
          {group ? (
            <span className="inline-flex items-center gap-2">
              <BloodTile group={group} size={28} />
            </span>
          ) : (
            <span className="text-ink-2">{t("req.needTime")}</span>
          )}
        </Row>
        <Row
          label={t("req.field.bags")}
          field="bags"
          from={edits.units ? null : u.units.source}
          action={
            picking === "bags" ? (
              <div className="flex items-center gap-2" role="group" aria-label={t("req.bagsLabel")}>
                <Button variant="outline" aria-label="-" onClick={() => onEdit({ ...edits, units: Math.max(1, (units ?? 1) - 1) })}>
                  -
                </Button>
                <span className="w-6 text-center font-semibold">{units}</span>
                <Button variant="outline" aria-label="+" onClick={() => onEdit({ ...edits, units: Math.min(10, (units ?? 1) + 1) })}>
                  +
                </Button>
                <Button variant="quiet" onClick={() => setPicking(null)}>
                  {t("common.close")}
                </Button>
              </div>
            ) : (
              <Button variant="quiet" onClick={() => setPicking("bags")}>
                {t("req.change")}
              </Button>
            )
          }
        >
          {units ?? <span className="text-ink-2">{t("req.needTime")}</span>}
          {unitsAssumed && (
            <span className="ms-2 text-caption font-semibold text-amber">
              {t("req.assumed")}: {t("req.assumedBags")}
            </span>
          )}
        </Row>
        <Row
          label={t("req.field.hospital")}
          field="hospital"
          from={edits.hospital ? null : u.hospital_text.source}
          action={
            <Button variant="quiet" onClick={() => setPicking(picking === "hospital" ? null : "hospital")}>
              {t("req.change")}
            </Button>
          }
        >
          {hospitalName ? (
            <>
              {hospitalName}
              {hospital && (
                <span className="block text-caption font-normal text-ink-2">
                  {[hospital.area, hospital.city].filter(Boolean).join(", ")}
                </span>
              )}
              {!hospital && <span className="block text-caption font-normal text-amber">{t("req.unlisted")}</span>}
            </>
          ) : (
            <span className="text-ink-2">{t("req.needTime")}</span>
          )}
        </Row>
        {picking === "hospital" && (
          <HospitalPicker
            onPick={(h) => {
              onEdit({ ...edits, hospital: h });
              setPicking(null);
            }}
          />
        )}
        <Row label={t("req.field.needed")} field="needed" from={u.needed_by.source}>
          {u.needed_by.value ? formatWhen(u.needed_by.value, lang) : <span className="text-ink-2">{t("req.needTime")}</span>}
        </Row>
        <Row label={t("req.field.urgency")} field="needed">
          <span className="inline-flex flex-wrap items-center gap-2">
            <UrgencyChip urgency={u.urgency} />
            <span className="font-normal" dir="auto">
              {u.urgency_reason}
            </span>
          </span>
        </Row>
      </dl>
      {notMentioned && <p className="mt-3 text-caption text-ink-2">{t("req.notMentioned", { items: notMentioned })}</p>}
    </section>
  );
}

export function HospitalPicker({ onPick }: { onPick: (h: Hospital) => void }) {
  const { t } = useI18n();
  const [q, setQ] = useState("");
  const [results, setResults] = useState<Hospital[]>([]);

  async function search(value: string) {
    setQ(value);
    try {
      setResults(await api.get<Hospital[]>(`/hospitals?limit=8&q=${encodeURIComponent(value)}`));
    } catch {
      setResults([]);
    }
  }
  return (
    <div className="mb-2 rounded-control bg-sunken p-3">
      <label className="block text-caption font-medium" htmlFor="hq">
        {t("req.search")}
      </label>
      <TextInput id="hq" value={q} onChange={(e) => search(e.target.value)} className="mt-1 bg-surface" autoFocus />
      <ul className="mt-2 space-y-1">
        {results.map((h) => (
          <li key={h.id}>
            <button
              type="button"
              onClick={() => onPick(h)}
              className={cx("w-full rounded-control bg-surface px-3 py-2 text-start hover:bg-paper")}
            >
              <span className="font-medium">{h.name}</span>
              <span className="block text-caption text-ink-2">{[h.area, h.city].filter(Boolean).join(", ")}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
