"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BloodTile, Button, GroupPicker, LinkButton, Notice, Skeleton, UrgencyChip } from "@/components/ui";
import { api, ApiError, type DonorProfile, type MyOffers, type OfferView } from "@/lib/api";
import { formatDate, formatWhen } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

const POLL_MS = 8000;

export default function DonorHome() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [me, setMe] = useState<DonorProfile | null>(null);
  const [signedOut, setSignedOut] = useState(false);
  const [offers, setOffers] = useState<MyOffers>({ open: [], history: [] });
  const [busy, setBusy] = useState<string | null>(null);
  const [closed, setClosed] = useState(false);

  useEffect(() => {
    api
      .get<DonorProfile>("/donors/me")
      .then(setMe)
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) setSignedOut(true);
      });
  }, []);

  useEffect(() => {
    if (signedOut) return;
    const load = () => api.get<MyOffers>("/donors/me/offers").then(setOffers).catch(() => undefined);
    void load();
    const id = setInterval(load, POLL_MS);
    return () => clearInterval(id);
  }, [signedOut]);

  async function respond(o: OfferView, action: "accept" | "decline") {
    setBusy(o.id);
    setClosed(false);
    try {
      await api.post(`/donors/me/offers/${o.id}/respond`, { action, reason: action === "decline" ? "other" : null });
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setClosed(true);
    } finally {
      setBusy(null);
      setOffers(await api.get<MyOffers>("/donors/me/offers"));
    }
  }

  async function setAvailability(status: "available" | "unavailable" | "snoozed", days?: 7 | 30) {
    setMe(await api.post<DonorProfile>("/donors/me/availability", { status, snooze_days: days ?? null }));
  }

  async function remove() {
    if (!window.confirm(t("donor.deleteConfirm"))) return;
    await api.del("/donors/me");
    router.push("/");
  }

  if (signedOut) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 px-4 py-12">
        <Notice>{t("donor.login")}</Notice>
        <LinkButton href="/donor/join" variant="outline">
          {t("join.submit")}
        </LinkButton>
      </div>
    );
  }
  if (!me) {
    return (
      <div className="mx-auto max-w-2xl space-y-4 px-4 py-10">
        <Skeleton className="h-20" />
        <Skeleton className="h-32" />
      </div>
    );
  }

  const el = me.eligibility;
  const statusText =
    me.status === "available"
      ? t("donor.available")
      : me.status === "snoozed"
        ? t("donor.snoozed", { date: formatDate(me.snooze_until) })
        : t("donor.unavailable");

  return (
    <div className="mx-auto max-w-2xl px-4 pb-20 pt-8 sm:px-5 md:pt-12">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-h3" dir="auto">
            {t("donor.hi", { name: me.name.split(" ")[0] ?? me.name })}
          </h1>
          {me.sample && <p className="text-caption text-ink-2">{t("donor.sample")}</p>}
        </div>
        <BloodTile group={me.blood_group} size={72} />
      </div>

      {me.blood_group === "Unknown" && (
        <section className="mt-8 rounded-panel border border-line bg-sunken p-4 sm:p-5" aria-label={t("profile.setGroup")}>
          <h2 className="text-h6">{t("profile.setGroup")}</h2>
          <p className="mt-1 max-w-[56ch] text-ink-2">{t("profile.setGroupNote")}</p>
          <div className="mt-3">
            <GroupPicker
              value={null}
              onChange={(g) => {
                if (window.confirm(`${t("profile.setGroup")}: ${g}?`)) void api.patch<DonorProfile>("/donors/me", { blood_group: g }).then(setMe);
              }}
            />
          </div>
        </section>
      )}

      <section className="mt-8 rounded-panel border border-line bg-surface p-4 sm:p-5" aria-label={t("donor.available")}>
        <p className="font-semibold">{statusText}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          {me.status !== "available" ? (
            <Button variant="standard" onClick={() => void setAvailability("available")}>
              {t("donor.resume")}
            </Button>
          ) : (
            <>
              <Button variant="outline" onClick={() => void setAvailability("snoozed", 7)}>
                {t("donor.snooze7")}
              </Button>
              <Button variant="outline" onClick={() => void setAvailability("snoozed", 30)}>
                {t("donor.snooze30")}
              </Button>
              <Button variant="quiet" onClick={() => void setAvailability("unavailable")}>
                {t("donor.pause")}
              </Button>
            </>
          )}
        </div>
        <p className="mt-4">
          {el.eligible ? t("donor.eligibleNow") : el.eligible_on ? t("donor.eligibleFrom", { date: formatDate(el.eligible_on) }) : el.message}
        </p>
        <p className="mt-1 text-caption text-ink-2">{el.note}</p>
      </section>

      <section className="mt-8" aria-labelledby="open">
        <h2 id="open" className="text-h5">
          {t("donor.open")}
        </h2>
        {closed && <div className="mt-3"><Notice>{t("donor.offerClosed")}</Notice></div>}
        {offers.open.length === 0 ? (
          <p className="mt-2 text-ink-2">{t("donor.noOffers")}</p>
        ) : (
          <ul className="mt-3 space-y-3">
            {offers.open.map((o) => (
              <li key={o.id} className="rounded-panel border border-line bg-surface p-4 sm:p-5">
                <div className="flex items-start gap-4">
                  {o.blood_group && <BloodTile group={o.blood_group} size={44} />}
                  <div className="min-w-0 flex-1">
                    <p className="font-semibold" dir="auto">
                      {o.hospital}
                    </p>
                    <p className="text-ink-2">
                      {[o.area, o.distance_km != null ? t("donor.offerFrom", { km: o.distance_km.toFixed(1) }) : null].filter(Boolean).join(". ")}
                    </p>
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      {o.urgency && <UrgencyChip urgency={o.urgency} />}
                      {o.needed_by && <span className="text-ink-2">{formatWhen(o.needed_by, lang)}</span>}
                    </div>
                    {o.reason && <p className="mt-2 text-ink-2" dir="auto">{o.reason}</p>}
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <Button variant="blood" busy={busy === o.id} onClick={() => void respond(o, "accept")}>
                    {t("donor.accept")}
                  </Button>
                  <Button variant="outline" busy={busy === o.id} onClick={() => void respond(o, "decline")}>
                    {t("donor.decline")}
                  </Button>
                </div>
                <p className="mt-3 text-caption text-ink-2">
                  {t("donor.shareNote")}
                  {o.expires_at ? ` ${t("donor.expiresAt", { when: formatWhen(o.expires_at, lang) })}.` : ""}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      {offers.history.some((o) => o.status === "accepted") && (
        <section className="mt-8" aria-labelledby="accepted">
          <h2 id="accepted" className="text-h5">
            {t("donor.accepted")}
          </h2>
          <ul className="mt-3 space-y-3">
            {offers.history
              .filter((o) => o.status === "accepted")
              .map((o) => (
                <li key={o.id} className="rounded-panel border border-line bg-surface p-4">
                  <p className="font-semibold" dir="auto">{o.hospital}</p>
                  <p className="text-ink-2">{o.area}</p>
                  {o.patient && (
                    <p className="mt-2" dir="auto">
                      {t("donor.patient")}:{" "}
                      {[o.patient.name, o.patient.age != null ? String(o.patient.age) : null, o.patient.condition].filter(Boolean).join(", ")}
                    </p>
                  )}
                  {o.requester_phone && (
                    <p className="mt-2">
                      {t("donor.requesterPhone")}:{" "}
                      <a className="tnum" dir="ltr" href={`tel:${o.requester_phone}`}>
                        {o.requester_phone}
                      </a>
                    </p>
                  )}
                  {o.hospital_lat != null && o.hospital_lng != null && (
                    <p className="mt-1">
                      <a href={`https://www.openstreetmap.org/?mlat=${o.hospital_lat}&mlon=${o.hospital_lng}#map=16/${o.hospital_lat}/${o.hospital_lng}`} target="_blank" rel="noreferrer">
                        {o.hospital}
                      </a>
                    </p>
                  )}
                </li>
              ))}
          </ul>
        </section>
      )}

      <section className="mt-8" aria-labelledby="hist">
        <h2 id="hist" className="text-h5">
          {t("donor.history")}
        </h2>
        <p className="mt-2">{t("donor.helped", { n: me.stats.requests_helped ?? 0 })}</p>
        <p className="text-ink-2">
          {me.last_donation_date ? t("donor.lastDonation", { date: formatDate(me.last_donation_date) }) : t("donor.noDonation")}
        </p>
        <p className="mt-1 text-caption text-ink-2">
          {t("donor.stats", { a: me.stats.offers_received, b: me.stats.replied, c: me.stats.accepted, d: me.stats.showed_up })}
        </p>
      </section>

      <div className="mt-12 border-t border-line pt-6">
        <Button variant="quiet" onClick={() => void remove()}>
          {t("donor.delete")}
        </Button>
      </div>
    </div>
  );
}
