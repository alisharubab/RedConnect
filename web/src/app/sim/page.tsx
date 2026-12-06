"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Notice } from "@/components/ui";
import { api, type SimMessage, type SimPhone } from "@/lib/api";
import { formatClock } from "@/lib/format";

const POLL_MS = 1500;
// a fixed pin in G-8, Islamabad, used by the "Share location" button of every simulated phone
const PIN = { lat: 33.7064, lng: 73.0522 };

function Phone({ phone }: { phone: SimPhone }) {
  const [messages, setMessages] = useState<SimMessage[]>([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const digits = phone.phone.replace("+", "");

  const load = useCallback(async () => {
    try {
      setMessages((await api.get<{ messages: SimMessage[] }>(`/sim/outbox/${digits}`)).messages);
    } catch {
      /* the next poll retries */
    }
  }, [digits]);

  useEffect(() => {
    void load();
    const id = setInterval(load, POLL_MS);
    return () => clearInterval(id);
  }, [load]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages.length]);

  async function send(body: { text?: string; button_id?: string; lat?: number; lng?: number }) {
    setSending(true);
    try {
      await api.post("/sim/inbound", { phone: phone.phone, ...body });
      setText("");
      await load();
    } finally {
      setSending(false);
    }
  }

  // buttons stay live on the newest message that has them, until the person answers it
  let lastIdx = -1;
  messages.forEach((m, i) => {
    if (m.direction === "out" && ((m.body.buttons ?? []).length > 0 || m.kind === "location_request")) lastIdx = i;
    else if (m.direction === "in" && i > lastIdx) lastIdx = -1;
  });

  return (
    <section className="flex h-[34rem] min-w-0 flex-col overflow-hidden rounded-sheet border border-line bg-surface" aria-label={phone.label}>
      <header className="flex items-baseline justify-between gap-2 border-b border-line bg-sunken px-4 py-2.5">
        <h2 className="text-h6">{phone.label}</h2>
        <span className="tnum text-caption text-ink-2" dir="ltr">
          {phone.phone}
          {phone.blood_group ? `, ${phone.blood_group}` : ""}
        </span>
      </header>
      <div className="flex-1 space-y-2 overflow-y-auto px-3 py-3" aria-live="polite">
        {messages.length === 0 && (
          <p className="px-1 text-ink-2">
            {phone.role === "requester" ? "Type a blood request, for example: PIMS mein kal subah tak 1 bag O+ chahiye." : "Messages for this donor appear here when a request needs them."}
          </p>
        )}
        {messages.map((m, i) => {
          const mine = m.direction === "in";
          const btns = m.body.buttons ?? [];
          return (
            <div key={m.id} className={mine ? "flex justify-end" : "flex justify-start"}>
              <div className={`max-w-[85%] rounded-panel px-3 py-2 ${mine ? "bg-ink text-white" : "border border-line bg-paper"}`}>
                {m.kind === "location" ? (
                  <p dir="auto">Hospital pin: {m.body.name ?? "location"}</p>
                ) : m.kind === "location_request" ? (
                  <p dir="auto">{m.body.text}</p>
                ) : (
                  <p dir="auto" className="whitespace-pre-wrap">
                    {m.body.text || (m.body.button_id ? "Tapped a button" : "")}
                  </p>
                )}
                {btns.length > 0 && i === lastIdx && (
                  <div className="mt-2 flex flex-col gap-1.5">
                    {btns.map((b) => (
                      <button
                        key={b.id}
                        type="button"
                        disabled={sending}
                        onClick={() => void send({ button_id: b.id })}
                        className="min-h-10 rounded-control border border-ink bg-surface px-3 py-1.5 text-ink hover:bg-sunken disabled:opacity-50"
                      >
                        {b.title}
                      </button>
                    ))}
                  </div>
                )}
                {m.kind === "location_request" && i === lastIdx && (
                  <button
                    type="button"
                    disabled={sending}
                    onClick={() => void send(PIN)}
                    className="mt-2 min-h-10 w-full rounded-control border border-ink bg-surface px-3 py-1.5 text-ink hover:bg-sunken disabled:opacity-50"
                  >
                    Send location
                  </button>
                )}
                <p className={`mt-1 text-caption tnum ${mine ? "text-white/70" : "text-ink-2"}`}>{formatClock(m.ts)}</p>
              </div>
            </div>
          );
        })}
        <div ref={end} />
      </div>
      <form
        className="flex gap-2 border-t border-line p-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) void send({ text: text.trim() });
        }}
      >
        <label className="sr-only" htmlFor={`msg-${digits}`}>
          Message from {phone.label}
        </label>
        <input
          id={`msg-${digits}`}
          dir="auto"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={phone.role === "requester" ? "PIMS mein kal subah tak 1 bag O+ chahiye" : "haan, 20 minute mein"}
          className="min-h-11 min-w-0 flex-1 rounded-control border border-line bg-surface px-3"
        />
        <Button variant="standard" busy={sending} disabled={!text.trim()}>
          Send
        </Button>
      </form>
    </section>
  );
}

export default function SimPage() {
  const [phones, setPhones] = useState<SimPhone[] | null>(null);
  const [demo, setDemo] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    api
      .get<{ phones: SimPhone[]; demo_mode: boolean }>("/sim/personas")
      .then((r) => {
        setPhones(r.phones);
        setDemo(r.demo_mode);
      })
      .catch(() => setError(true));
  }, []);

  return (
    <div className="mx-auto max-w-[80rem] px-4 pb-16 pt-6 sm:px-5 md:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-h4">Simulated WhatsApp, for demos</h1>
        <Link href="/admin" className="font-medium">
          Open the coordinator console
        </Link>
      </div>
      <p className="mt-2 max-w-3xl text-ink-2">
        These three phones are not real. Messages are stored in the database and no WhatsApp number is used. The two donors are sample people near
        PIMS, both O+. Send a request from the requester, then answer as a donor.
      </p>
      {demo && (
        <div className="mt-3">
          <Notice>Demo clock is on: timers run faster than real time.</Notice>
        </div>
      )}
      {error && (
        <div className="mt-4">
          <Notice tone="error">The simulator is switched off on this server.</Notice>
        </div>
      )}
      <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {phones ? phones.map((p) => <Phone key={p.phone} phone={p} />) : null}
      </div>
    </div>
  );
}
