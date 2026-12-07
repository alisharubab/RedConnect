"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { Button, GroupPicker, Label, Notice, Segmented, TextInput } from "@/components/ui";
import { api, ApiError, type Area, type Group } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

export default function JoinPage() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [areas, setAreas] = useState<Area[]>([]);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [group, setGroup] = useState<Group | "Unknown" | null>(null);
  const [sex, setSex] = useState<"male" | "female" | "other" | null>(null);
  const [dob, setDob] = useState("");
  const [weight, setWeight] = useState<"under_50" | "50_plus" | null>(null);
  const [areaId, setAreaId] = useState("");
  const [last, setLast] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<Area[]>("/areas").then(setAreas).catch(() => setAreas([]));
  }, []);

  const byCity = useMemo(() => {
    const m = new Map<string, Area[]>();
    for (const a of areas) m.set(a.city, [...(m.get(a.city) ?? []), a]);
    return [...m.entries()].map(([city, list]) => [city, list.sort((x, y) => x.name.localeCompare(y.name, undefined, { numeric: true }))] as const);
  }, [areas]);

  const ready = name.trim().length >= 2 && phone && group && sex && dob && weight && areaId && consent;

  async function submit() {
    if (!group || !sex || !weight) return;
    setBusy(true);
    setError(null);
    try {
      await api.post("/donors", {
        name: name.trim(),
        phone,
        blood_group: group,
        sex,
        dob,
        weight_band: weight,
        area_id: areaId,
        last_donation_date: last || null,
        consent,
        language: lang,
      });
      router.push("/donor");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("common.error"));
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 pb-20 pt-8 sm:px-5 md:pt-12">
      <h1 className="text-h3">{t("join.title")}</h1>
      <p className="mt-2 max-w-[60ch] text-ink-2">{t("join.sub")}</p>

      <form
        className="mt-8 space-y-6"
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <div>
          <Label htmlFor="name">{t("join.name")}</Label>
          <TextInput id="name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required className="mt-1.5" />
        </div>
        <div>
          <Label htmlFor="phone">{t("join.phone")}</Label>
          <TextInput id="phone" type="tel" inputMode="tel" dir="ltr" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="0300 1234567" autoComplete="tel" required className="mt-1.5 max-w-xs" />
        </div>
        <div>
          <Label hint={t("join.groupHint")}>{t("join.group")}</Label>
          <div className="mt-2">
            <GroupPicker value={group === "Unknown" ? null : group} onChange={setGroup} />
            <label className="mt-3 flex items-start gap-3">
              <input
                type="checkbox"
                checked={group === "Unknown"}
                onChange={(e) => setGroup(e.target.checked ? "Unknown" : null)}
                className="mt-1.5 h-5 w-5 accent-[#232A35]"
              />
              <span>{t("join.groupUnknown")}</span>
            </label>
            {group === "Unknown" && <p className="mt-2 max-w-[56ch] text-caption text-ink-2">{t("join.groupUnknownNote")}</p>}
          </div>
        </div>
        <div>
          <Label>{t("join.sex")}</Label>
          <div className="mt-2">
            <Segmented
              label={t("join.sex")}
              value={sex}
              onChange={setSex}
              options={[
                { value: "male", label: t("join.male") },
                { value: "female", label: t("join.female") },
                { value: "other", label: t("join.other") },
              ]}
            />
          </div>
        </div>
        <div>
          <Label htmlFor="dob">{t("join.dob")}</Label>
          <TextInput id="dob" type="date" dir="ltr" value={dob} onChange={(e) => setDob(e.target.value)} required max={new Date().toISOString().slice(0, 10)} className="mt-1.5 max-w-xs" />
        </div>
        <div>
          <Label>{t("join.weight")}</Label>
          <div className="mt-2">
            <Segmented
              label={t("join.weight")}
              value={weight}
              onChange={setWeight}
              options={[
                { value: "under_50", label: t("join.under50") },
                { value: "50_plus", label: t("join.over50") },
              ]}
            />
          </div>
        </div>
        <div>
          <Label htmlFor="area">{t("join.area")}</Label>
          <select
            id="area"
            value={areaId}
            onChange={(e) => setAreaId(e.target.value)}
            required
            className="mt-1.5 min-h-11 w-full max-w-sm rounded-control border border-line bg-sunken px-3 py-2.5 md:min-h-10"
          >
            <option value="">{t("join.areaPick")}</option>
            {byCity.map(([city, list]) => (
              <optgroup key={city} label={city}>
                {list.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor="last">{t("join.last")}</Label>
          <TextInput id="last" type="date" dir="ltr" value={last} onChange={(e) => setLast(e.target.value)} max={new Date().toISOString().slice(0, 10)} className="mt-1.5 max-w-xs" />
        </div>
        <label className="flex items-start gap-3">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1.5 h-5 w-5 accent-[#232A35]" />
          <span>
            {t("join.consentLabel")}
            <span className="block text-caption text-ink-2">{t("join.consent")}</span>
          </span>
        </label>
        {error && <Notice tone="error">{error}</Notice>}
        <div>
          <Button type="submit" variant="blood" busy={busy} disabled={!ready} className="w-full sm:w-auto">
            {t("join.submit")}
          </Button>
          <p className="mt-3 text-caption text-ink-2">{t("join.precheck")}</p>
        </div>
      </form>
    </div>
  );
}
