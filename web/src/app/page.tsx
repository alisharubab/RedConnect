"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { RequestLabel } from "@/components/request-label";
import { Button, LinkButton, Skeleton, TextArea } from "@/components/ui";
import { api, type BoardItem } from "@/lib/api";
import { DRAFT_KEY } from "@/lib/draft";
import { useI18n } from "@/lib/i18n";

export default function Home() {
  const { t } = useI18n();
  const router = useRouter();
  const [text, setText] = useState("");
  const [board, setBoard] = useState<BoardItem[] | null>(null);
  const [boardError, setBoardError] = useState(false);

  useEffect(() => {
    api
      .get<{ requests: BoardItem[] }>("/board")
      .then((r) => setBoard(r.requests))
      .catch(() => setBoardError(true));
  }, []);

  function start() {
    // The message stays in this browser tab, not in the address bar.
    sessionStorage.setItem(DRAFT_KEY, text.trim());
    router.push("/request");
  }

  const anySample = board?.some((b) => b.sample);

  return (
    <div className="mx-auto max-w-[75rem] px-4 pb-28 pt-8 sm:px-5 md:px-6 md:pb-16 md:pt-12">
      <div className="grid gap-10 lg:grid-cols-[1.1fr_1fr] lg:gap-14">
        <section aria-labelledby="home-title">
          <h1 id="home-title" className="max-w-[18ch] text-[clamp(2rem,5vw,3rem)]">
            {t("home.title")}
          </h1>
          <p className="mt-3 max-w-[60ch] text-ink-2">{t("home.sub")}</p>
          <div className="mt-6">
            <label htmlFor="msg" className="sr-only">
              {t("req.messageLabel")}
            </label>
            <TextArea
              id="msg"
              rows={4}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t("home.placeholder")}
              className="text-h6"
            />
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <Button variant="blood" onClick={start} className="w-full sm:w-auto" data-testid="home-request">
                {t("home.cta")}
              </Button>
            </div>
          </div>

          <section className="mt-12" aria-labelledby="how">
            <h2 id="how" className="text-h5">
              {t("home.how")}
            </h2>
            <ol className="mt-4 max-w-[60ch] space-y-3">
              {(["home.how1", "home.how2", "home.how3", "home.how4"] as const).map((k, i) => (
                <li key={k} className="flex gap-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink font-display font-semibold text-white">
                    {i + 1}
                  </span>
                  <span className="pt-0.5">{t(k)}</span>
                </li>
              ))}
            </ol>
          </section>
        </section>

        <section aria-labelledby="board-title" className="board-in">
          <h2 id="board-title" className="text-h5">
            {t("home.boardTitle")}
          </h2>
          <div className="mt-4 space-y-3">
            {board === null && !boardError && (
              <>
                <Skeleton className="h-36" />
                <Skeleton className="h-36" />
              </>
            )}
            {boardError && <p className="rounded-panel bg-sunken px-4 py-3">{t("home.boardError")}</p>}
            {board?.length === 0 && <p className="rounded-panel bg-sunken px-4 py-3">{t("home.boardEmpty")}</p>}
            {board?.map((b, i) => <RequestLabel key={i} item={b} />)}
          </div>
          {anySample && <p className="mt-3 text-caption text-ink-2">{t("home.sampleNote")}</p>}
        </section>
      </div>

      <section className="mt-14 grid gap-8 border-t border-line pt-10 md:grid-cols-2">
        <div>
          <h2 className="text-h5">{t("home.donorTitle")}</h2>
          <p className="mt-2 max-w-[56ch] text-ink-2">{t("home.donorText")}</p>
          <div className="mt-4">
            <LinkButton href="/donor/join" variant="outline">
              {t("home.donorCta")}
            </LinkButton>
          </div>
        </div>
        <p className="self-end text-ink-2">{t("home.coverage")}</p>
      </section>

      <footer className="mt-14 space-y-1 border-t border-line pt-6 text-caption text-ink-2">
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
