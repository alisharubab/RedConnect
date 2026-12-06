"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { BagMeter, BloodTile, Button, Notice, Skeleton, StatusChip, UrgencyChip } from "@/components/ui";
import { api, ApiError, type MyDonor, type Track } from "@/lib/api";
import { formatClock, formatWhen } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

const POLL_MS = 8000;

export default function TrackingPage() {
  const { code } = useParams<{ code: string }>();
  const { t, lang } = useI18n();
  const [data, setData] = useState<Track | null>(null);
  const [missing, setMissing] = useState(false);
  const [confirm, setConfirm] = useState<"cancel" | "covered_elsewhere" | null>(null);
  const [menu, setMenu] = useState(false);
  const [copied, setCopied] = useState(false);
  const [mine, setMine] = useState<MyDonor[]>([]);
  const [busyOffer, setBusyOffer] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await api.get<Track>(`/requests/track/${code}`));
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setMissing(true);
    }
    try {
      // 403 for anyone but the requester's own browser: the numbers are never in the public view (BR-08)
      setMine((await api.get<{ donors: MyDonor[] }>(`/requests/track/${code}/mine`)).donors);
    } catch {
      setMine([]);
    }
  }, [code]);

  async function donation(offerId: string, action: "donated" | "no_show") {
    setBusyOffer(offerId);
    try {
      setData(await api.post<Track>(`/requests/track/${code}/offers/${offerId}/${action}`));
      await load();
    } finally {
      setBusyOffer(null);
    }
  }

  useEffect(() => {
    void load();
    const id = setInterval(load, POLL_MS);
    return () => clearInterval(id);
  }, [load]);

  async function act(action: "cancel" | "covered_elsewhere") {
    setConfirm(null);
    setMenu(false);
    try {
      setData(await api.post<Track>(`/requests/track/${code}/action`, { action }));
    } catch {
      /* the page keeps its last state; the next poll shows the truth */
    }
  }

  async function share() {
    await navigator.clipboard?.writeText(window.location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  }

  if (missing) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12">
        <Notice tone="error">{t("track.notFound")}</Notice>
      </div>
    );
  }
  if (!data) {
    return (
      <div className="mx-auto max-w-3xl space-y-4 px-4 py-10">
        <Skeleton className="h-28" />
        <Skeleton className="h-20" />
        <Skeleton className="h-40" />
      </div>
    );
  }

  const open = data.status === "open" || data.status === "pending_review" || data.status === "covered";
  const onTheWay = data.donors.filter((d) => d.status === "accepted").length;
  const place = [data.area, data.city].filter(Boolean).join(", ");

  return (
    <div className="mx-auto max-w-3xl px-4 pb-24 pt-8 sm:px-5 md:px-6 md:pt-12">
      <div className="flex items-start gap-4">
        <BloodTile group={data.blood_group} size={72} />
        <div className="min-w-0 flex-1">
          <h1 className="text-h4" dir="auto">
            {data.hospital}
          </h1>
          {place && <p className="text-ink-2">{place}</p>}
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <StatusChip status={data.status} />
            <UrgencyChip urgency={data.urgency} />
          </div>
        </div>
      </div>

      <dl className="mt-5 grid gap-1 text-ink-2">
        {data.needed_by && <div>{t("track.neededBy", { when: formatWhen(data.needed_by, lang) })}</div>}
        {data.urgency_reason && <div dir="auto">{data.urgency_reason}</div>}
        <div className="tnum">{t("track.title", { code: data.code })}</div>
      </dl>

      {data.pending_review && <div className="mt-5"><Notice tone="warn">{t("track.review")}</Notice></div>}

      <section className="mt-8 rounded-panel border border-line bg-surface p-4 sm:p-5" aria-label={t("req.field.bags")}>
        <BagMeter needed={data.units_needed} covered={data.units_covered} onTheWay={onTheWay} />
      </section>

      {mine.length > 0 && (
        <section className="mt-8" aria-labelledby="mine">
          <h2 id="mine" className="text-h5">
            {t("track.mine")}
          </h2>
          <ul className="mt-3 divide-y divide-line rounded-panel border border-line bg-surface">
            {mine.map((d) => (
              <li key={d.offer_id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <p className="font-medium" dir="auto">
                    {d.first_name}
                    {d.sample && <span className="ms-2 text-caption font-normal text-ink-2">{t("donor.sample")}</span>}
                  </p>
                  <a className="tnum" dir="ltr" href={`tel:${d.phone}`} aria-label={t("track.call", { name: d.first_name })}>
                    {d.phone}
                  </a>
                  {d.eta_minutes != null && <p className="text-caption text-ink-2">{t("track.etaMin", { n: d.eta_minutes })}</p>}
                </div>
                {d.status === "accepted" ? (
                  <div className="flex gap-2">
                    <Button variant="standard" busy={busyOffer === d.offer_id} onClick={() => void donation(d.offer_id, "donated")}>
                      {t("track.donated")}
                    </Button>
                    <Button variant="outline" busy={busyOffer === d.offer_id} onClick={() => void donation(d.offer_id, "no_show")}>
                      {t("track.noShow")}
                    </Button>
                  </div>
                ) : (
                  <span className="text-ink-2">{d.status === "donated" ? t("track.donatedDone") : t("track.noShowDone")}</span>
                )}
              </li>
            ))}
          </ul>
          <p className="mt-2 text-caption text-ink-2">{t("track.mineNote")}</p>
        </section>
      )}

      <section className="mt-8" aria-labelledby="donors">
        <h2 id="donors" className="text-h5">
          {t("track.donors")}
        </h2>
        {data.donors.length === 0 ? (
          <p className="mt-2 text-ink-2">{t("track.noDonors")}</p>
        ) : (
          <ul className="mt-3 divide-y divide-line rounded-panel border border-line bg-surface">
            {data.donors.map((d, i) => (
              <li key={i} className="flex items-center justify-between gap-3 px-4 py-3">
                <span className="font-medium" dir="auto">
                  {d.first_name}
                </span>
                {d.eta_minutes != null && <span className="text-ink-2">{t("track.etaMin", { n: d.eta_minutes })}</span>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="mt-8" aria-labelledby="timeline">
        <h2 id="timeline" className="text-h5">
          {t("track.timeline")}
        </h2>
        <ol className="mt-3 space-y-3">
          {data.timeline.map((e, i) => (
            <li key={i} className="flex gap-4">
              <span className="w-20 shrink-0 text-ink-2 tnum">{formatClock(e.ts)}</span>
              <span dir="auto">{e.message}</span>
            </li>
          ))}
        </ol>
      </section>

      <div className="mt-10 flex flex-wrap items-center gap-3 border-t border-line pt-6">
        <Button variant="outline" onClick={() => void share()}>
          {copied ? t("track.copied") : t("track.share")}
        </Button>
        {open && (
          <div className="relative">
            <Button variant="quiet" aria-expanded={menu} onClick={() => setMenu((m) => !m)}>
              {t("track.menu")}
            </Button>
            {menu && (
              <div className="absolute start-0 z-10 mt-1 w-64 rounded-panel border border-line bg-surface p-1 shadow-float">
                <button className="block w-full rounded-control px-3 py-2.5 text-start hover:bg-sunken" onClick={() => setConfirm("covered_elsewhere")}>
                  {t("track.covered")}
                </button>
                <button className="block w-full rounded-control px-3 py-2.5 text-start hover:bg-sunken" onClick={() => setConfirm("cancel")}>
                  {t("track.cancel")}
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {confirm && (
        <div role="dialog" aria-modal="true" aria-label="Confirm" className="fixed inset-0 z-20 flex items-end justify-center bg-ink/40 sm:items-center">
          <div className="w-full max-w-md rounded-t-sheet bg-surface p-6 shadow-float sm:rounded-sheet">
            <p>{confirm === "cancel" ? t("track.confirmCancel") : t("track.confirmCovered")}</p>
            <div className="mt-5 flex gap-3">
              <Button variant="standard" onClick={() => void act(confirm)}>
                {t("track.yes")}
              </Button>
              <Button variant="outline" onClick={() => setConfirm(null)} autoFocus>
                {t("track.no")}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
