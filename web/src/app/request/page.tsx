"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { UnderstandingPanel, type Edits } from "@/components/understanding";
import { BloodTile, Button, GroupPicker, Label, Notice, TextArea, TextInput } from "@/components/ui";
import { api, ApiError, type Hospital, type ShownGroup, type Understanding } from "@/lib/api";
import { DRAFT_KEY } from "@/lib/draft";
import { useI18n } from "@/lib/i18n";

interface Confirmed {
  code: string;
}

export default function RequestPage() {
  const { t, lang } = useI18n();
  const router = useRouter();
  const [text, setText] = useState("");
  const [phone, setPhone] = useState("");
  const [u, setU] = useState<Understanding | null>(null);
  const [messages, setMessages] = useState<string[]>([]);
  const [edits, setEdits] = useState<Edits>({});
  const [answer, setAnswer] = useState("");
  const [share, setShare] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const saved = sessionStorage.getItem(DRAFT_KEY);
    if (saved) setText(saved);
  }, []);

  const step = u ? 2 : 1;

  async function read() {
    setBusy(true);
    setError(null);
    try {
      // everything travels in the one message: the team format, or free text in any language
      const full = text.trim();
      const res = await api.post<Understanding>("/requests/draft", {
        text: full,
        contact_phone: phone.trim(),
        channel: "web",
        language: lang === "ur" ? "ur" : "en",
      });
      setMessages([full]);
      setU(res);
      sessionStorage.removeItem(DRAFT_KEY);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("req.error.generic"));
    } finally {
      setBusy(false);
    }
  }

  async function sendAnswer() {
    if (!u || !answer.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.post<Understanding>(`/requests/draft/${u.draft_id}/answer`, { text: answer.trim() });
      setMessages((m) => [...m, answer.trim()]);
      setAnswer("");
      setU(res);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  }

  const group: ShownGroup | null = edits.blood_group ?? u?.blood_group.value ?? null;
  const hospitalOk =
    !!edits.hospital || (!!u && !u.blocking.includes("hospital") && !(u.hospital?.ambiguous ?? false));
  const canConfirm = !!u && !!group && hospitalOk;

  async function confirm() {
    if (!u) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.post<Confirmed>(`/requests/draft/${u.draft_id}/confirm`, {
        share_requester_phone: share,
        edits: {
          blood_group: edits.blood_group ?? null,
          units: edits.units ?? null,
          hospital_id: edits.hospital?.id ?? null,
        },
      });
      router.push(`/r/${res.code}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("common.error"));
      setBusy(false);
    }
  }

  function pickHospital(h: Hospital) {
    setEdits((e) => ({ ...e, hospital: h }));
  }

  return (
    <div className="mx-auto max-w-3xl px-4 pb-24 pt-8 sm:px-5 md:px-6 md:pt-12">
      <p className="text-caption text-ink-2" aria-live="polite">
        {t("req.step", { n: step, total: 3 })}
      </p>
      <h1 className="mt-1 text-h3">{t("req.title")}</h1>

      {!u && (
        <form
          className="mt-6 space-y-5"
          onSubmit={(e) => {
            e.preventDefault();
            void read();
          }}
        >
          <div>
            <Label htmlFor="text">{t("req.messageLabel")}</Label>
            <TextArea
              id="text"
              rows={8}
              required
              minLength={3}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t("home.placeholder")}
              className="mt-1.5 text-h6"
            />
            <div className="mt-2 flex flex-wrap items-center gap-3">
              <Button type="button" variant="outline" onClick={() => setText((v) => v.trim() || t("req.formatTemplate"))}>
                {t("req.useFormat")}
              </Button>
              <p className="text-caption text-ink-2">{t("req.formatNote")}</p>
            </div>
          </div>
          <div>
            <Label htmlFor="phone" hint={t("req.phoneHint")}>
              {t("req.phoneLabel")}
            </Label>
            <TextInput
              id="phone"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              required
              dir="ltr"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="0300 1234567"
              className="mt-1.5 max-w-xs"
            />
          </div>
          {error && <Notice tone="error">{error}</Notice>}
          <Button type="submit" variant="blood" busy={busy} className="w-full sm:w-auto">
            {busy ? t("req.reading") : t("req.next")}
          </Button>
        </form>
      )}

      {u && (
        <div className="mt-6 space-y-5">
          {u.used_fallback && <Notice tone="warn">{t("req.fallback")}</Notice>}
          <UnderstandingPanel u={u} message={messages.join("\n")} edits={edits} onEdit={setEdits} />

          {u.mentions_payment && <Notice tone="warn">{t("req.payment")}</Notice>}

          {!group && (
            <div>
              <p className="mb-2 font-medium">{t("req.pickGroup")}</p>
              <GroupPicker value={null} onChange={(g) => setEdits((e) => ({ ...e, blood_group: g }))} />
              <Button type="button" variant="outline" className="mt-3" onClick={() => setEdits((e) => ({ ...e, blood_group: "Any" }))}>
                {t("req.anyGroup")}
              </Button>
            </div>
          )}

          {u.hospital?.ambiguous && !edits.hospital && (
            <div>
              <p className="mb-2 font-medium">{t("req.pickHospital")}</p>
              <ul className="space-y-2">
                {[u.hospital.hospital, ...u.hospital.alternatives].map((h) => (
                  <li key={h.id}>
                    <button
                      type="button"
                      onClick={() => pickHospital(h)}
                      className="w-full rounded-panel border border-line bg-surface px-4 py-3 text-start hover:bg-sunken"
                    >
                      <span className="font-medium">{h.name}</span>
                      <span className="block text-caption text-ink-2">{[h.area, h.city].filter(Boolean).join(", ")}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {u.follow_up && !canConfirm && (
            <form
              className="rounded-panel border border-line bg-surface p-4"
              onSubmit={(e) => {
                e.preventDefault();
                void sendAnswer();
              }}
            >
              <p className="font-medium" dir="auto">
                {u.follow_up}
              </p>
              <div className="mt-3 flex gap-2">
                <TextInput
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder={t("req.answerPlaceholder")}
                  aria-label={u.follow_up}
                />
                <Button type="submit" variant="standard" busy={busy}>
                  {t("req.answer")}
                </Button>
              </div>
            </form>
          )}

          {canConfirm && group && (
            <div className="space-y-4 rounded-panel border border-line bg-surface p-4 sm:p-5">
              <div className="flex items-center gap-3">
                <BloodTile group={group} size={44} />
              </div>
              <label className="flex items-start gap-3">
                <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} className="mt-1.5 h-5 w-5 accent-[#232A35]" />
                <span>{t("req.share")}</span>
              </label>
              {error && <Notice tone="error">{error}</Notice>}
              <div className="flex flex-wrap gap-3">
                <Button variant="blood" busy={busy} onClick={() => void confirm()} data-testid="confirm">
                  {u.urgency === "critical" ? t("req.looksRight") : t("req.send")}
                </Button>
                <Button
                  variant="outline"
                  onClick={() => {
                    setU(null);
                    setEdits({});
                    setText(messages.join("\n"));
                  }}
                >
                  {t("req.fix")}
                </Button>
              </div>
            </div>
          )}
          {!canConfirm && error && <Notice tone="error">{error}</Notice>}
        </div>
      )}
    </div>
  );
}
