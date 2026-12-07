"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { RequestLabel } from "@/components/request-label";
import { BagMeter, BloodTile, LinkButton, Skeleton, UrgencyChip } from "@/components/ui";
import { api, type BoardItem } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

const STEPS = [
  ["land.s1t", "land.s1"],
  ["land.s2t", "land.s2"],
  ["land.s3t", "land.s3"],
  ["land.s4t", "land.s4"],
] as const;

/** The first screen. A deliberate step beyond UI/UX 8.1: the request box lives one click away on /request. */
export default function Home() {
  const { t } = useI18n();
  const [board, setBoard] = useState<BoardItem[] | null>(null);
  const [boardError, setBoardError] = useState(false);

  useEffect(() => {
    api
      .get<{ requests: BoardItem[] }>("/board")
      .then((r) => setBoard(r.requests))
      .catch(() => setBoardError(true));
  }, []);

  const anySample = board?.some((b) => b.sample);

  return (
    <div className="pb-24 md:pb-0">
      {/* hero */}
      <section aria-labelledby="home-title" className="bg-ink text-white">
        <div className="mx-auto grid max-w-[75rem] gap-10 px-4 pb-14 pt-12 sm:px-5 md:px-6 md:pb-20 md:pt-20 lg:grid-cols-[1.05fr_1fr] lg:items-center lg:gap-16">
          <div>
            <h1 id="home-title" className="max-w-[16ch] text-[clamp(2.25rem,6vw,3.75rem)] leading-[1.05] text-white">
              {t("land.title")}
            </h1>
            <p className="mt-5 max-w-[56ch] text-h6 text-white/80">{t("land.sub")}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <LinkButton href="/request" variant="blood" className="px-7 py-3 text-h6 ring-1 ring-white/30">
                {t("land.ctaRequest")}
              </LinkButton>
              <a
                href="/donor/join"
                className="btn inline-flex min-h-11 items-center justify-center rounded-control border border-white/70 px-7 py-3 text-h6 font-medium hover:bg-white/10"
                style={{ color: "#fff" }}
              >
                {t("land.ctaDonor")}
              </a>
            </div>
            <p className="mt-5 max-w-[52ch] text-caption text-white/70">{t("land.trust")}</p>
            <p className="mt-6 text-body text-white/90" aria-live="polite">
              {board === null && !boardError
                ? ""
                : board && board.length > 0
                  ? t("land.liveNow", { n: board.length })
                  : t("land.liveNone")}
            </p>
          </div>

          {/* worked example, built from the real components */}
          <div className="rounded-sheet bg-surface p-4 text-ink shadow-float sm:p-5" aria-labelledby="example-title">
            <div className="flex items-baseline justify-between gap-3">
              <h2 id="example-title" className="text-h6">
                {t("land.exampleTitle")}
              </h2>
              <span className="text-caption text-ink-2">{t("land.exampleSample")}</span>
            </div>
            <pre dir="ltr" className="mt-3 overflow-x-auto whitespace-pre-wrap rounded-control bg-sunken px-3.5 py-3 text-caption leading-relaxed">
              {t("land.exMessage")}
            </pre>
            <dl className="mt-4 divide-y divide-line">
              <div className="flex items-center justify-between gap-4 py-2.5">
                <dt className="text-ink-2">{t("land.exGroup")}</dt>
                <dd>
                  <BloodTile group="O+" size={44} />
                </dd>
              </div>
              <div className="flex items-center justify-between gap-4 py-2.5">
                <dt className="text-ink-2">{t("land.exHospital")}</dt>
                <dd className="text-end">{t("land.exHospitalValue")}</dd>
              </div>
              <div className="flex items-center justify-between gap-4 py-2.5">
                <dt className="text-ink-2">{t("land.exBags")}</dt>
                <dd>
                  <BagMeter needed={2} covered={1} onTheWay={1} showText={false} />
                </dd>
              </div>
              <div className="flex items-center justify-between gap-4 py-2.5">
                <dt className="text-ink-2">{t("land.exUrgency")}</dt>
                <dd>
                  <UrgencyChip urgency="urgent" />
                </dd>
              </div>
            </dl>
            <p className="mt-3 text-caption text-ink-2">{t("land.exNext")}</p>
          </div>
        </div>
      </section>

      {/* the format */}
      <section className="mx-auto max-w-[75rem] px-4 pt-14 sm:px-5 md:px-6 md:pt-20" aria-labelledby="format-title">
        <div className="grid gap-6 md:grid-cols-[1fr_1.2fr] md:gap-14">
          <div>
            <h2 id="format-title" className="text-h3">
              {t("land.formatTitle")}
            </h2>
            <p className="mt-3 max-w-[48ch] text-ink-2">{t("land.formatSub")}</p>
          </div>
          <pre dir="ltr" className="self-start rounded-panel border border-line bg-surface px-5 py-4 text-h6 leading-loose">
            {t("req.formatTemplate")}
          </pre>
        </div>
      </section>

      {/* steps */}
      <section className="mx-auto max-w-[75rem] px-4 pt-14 sm:px-5 md:px-6 md:pt-20" aria-labelledby="steps-title">
        <h2 id="steps-title" className="text-h3">
          {t("land.stepsTitle")}
        </h2>
        <ol className="mt-8 max-w-3xl">
          {STEPS.map(([title, text], i) => (
            <li key={title} className="relative flex gap-5 pb-8 last:pb-0">
              {i < STEPS.length - 1 && <span aria-hidden className="absolute start-[1.1875rem] top-11 h-[calc(100%-2.75rem)] w-px bg-line" />}
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-blood font-display text-h6 font-semibold text-white">
                {i + 1}
              </span>
              <div className="pt-1">
                <h3 className="text-h5">{t(title)}</h3>
                <p className="mt-1 max-w-[60ch] text-ink-2">{t(text)}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* who decides */}
      <section className="mx-auto mt-14 max-w-[75rem] px-4 sm:px-5 md:mt-20 md:px-6" aria-labelledby="safe-title">
        <div className="rounded-sheet border border-line bg-surface p-5 md:p-8">
          <h2 id="safe-title" className="text-h3">
            {t("land.safeTitle")}
          </h2>
          <div className="mt-6 grid gap-8 md:grid-cols-2 md:gap-12">
            <div>
              <h3 className="text-h5">{t("land.codeTitle")}</h3>
              <ul className="mt-3 space-y-2 text-ink-2">
                {(["land.code1", "land.code2", "land.code3"] as const).map((k) => (
                  <li key={k}>{t(k)}</li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="text-h5">{t("land.humanTitle")}</h3>
              <ul className="mt-3 space-y-2 text-ink-2">
                {(["land.human1", "land.human2", "land.human3"] as const).map((k) => (
                  <li key={k}>{t(k)}</li>
                ))}
              </ul>
            </div>
          </div>
          <p className="mt-6 border-t border-line pt-4 text-caption text-ink-2">{t("land.aiNote")}</p>
        </div>
      </section>

      {/* live board */}
      <section className="mx-auto max-w-[75rem] px-4 pt-14 sm:px-5 md:px-6 md:pt-20" aria-labelledby="board-title">
        <h2 id="board-title" className="text-h3">
          {t("home.boardTitle")}
        </h2>
        <div className="mt-6 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {board === null && !boardError && (
            <>
              <Skeleton className="h-36" />
              <Skeleton className="h-36" />
            </>
          )}
          {boardError && <p className="rounded-panel bg-sunken px-4 py-3 md:col-span-full">{t("home.boardError")}</p>}
          {board?.length === 0 && <p className="rounded-panel bg-sunken px-4 py-3 md:col-span-full">{t("home.boardEmpty")}</p>}
          {board?.map((b, i) => <RequestLabel key={i} item={b} />)}
        </div>
        {anySample && <p className="mt-3 text-caption text-ink-2">{t("home.sampleNote")}</p>}
      </section>

      {/* donor band */}
      <section className="mt-14 bg-blood-tint md:mt-20" aria-labelledby="donor-title">
        <div className="mx-auto flex max-w-[75rem] flex-col gap-6 px-4 py-12 sm:px-5 md:flex-row md:items-center md:justify-between md:px-6 md:py-16">
          <div>
            <h2 id="donor-title" className="max-w-[24ch] text-h3">
              {t("land.donorTitle")}
            </h2>
            <p className="mt-3 max-w-[56ch] text-ink-2">{t("land.donorText")}</p>
          </div>
          <LinkButton href="/donor/join" variant="blood" className="px-7 py-3 text-h6">
            {t("home.donorCta")}
          </LinkButton>
        </div>
      </section>

      <footer className="mx-auto max-w-[75rem] space-y-1 px-4 py-8 text-caption text-ink-2 sm:px-5 md:px-6">
        <p>{t("home.coverage")}</p>
        <p>{t("footer.synthetic")}</p>
        <p>
          {t("footer.maps")}{" "}
          <Link href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
            OpenStreetMap
          </Link>
        </p>
      </footer>

      <div className="fixed inset-x-0 bottom-0 border-t border-line bg-surface p-3 md:hidden">
        <LinkButton href="/request" variant="blood" block>
          {t("home.sticky")}
        </LinkButton>
      </div>
    </div>
  );
}
