"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useI18n } from "@/lib/i18n";
import { cx } from "./ui";

export function Header() {
  const { t, lang, setLang } = useI18n();
  const path = usePathname();
  if (path.startsWith("/admin")) return null; // the console has its own sidebar
  const links = [
    { href: "/request", label: t("nav.request") },
    { href: "/donor/join", label: t("nav.donor") },
  ];
  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex max-w-[75rem] items-center gap-4 px-4 py-3 sm:px-5 md:px-6">
        <Link href="/" className="plain flex shrink-0 items-center" aria-label="Red Connect">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logo.svg" alt="Red Connect" width={148} height={40} className="h-10 w-auto" />
        </Link>
        <nav aria-label="Main" className="ms-auto hidden items-center gap-1 md:flex">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cx("rounded-control px-3.5 py-2 font-medium text-ink hover:bg-sunken", path === l.href && "bg-sunken")}
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="ms-auto flex items-center rounded-control border border-line md:ms-2" role="group" aria-label="Language">
          {(["en", "ur"] as const).map((l) => (
            <button
              key={l}
              type="button"
              lang={l}
              aria-pressed={lang === l}
              onClick={() => setLang(l)}
              className={cx(
                "min-h-10 px-3 font-medium first:rounded-s-[9px] last:rounded-e-[9px]",
                lang === l ? "bg-ink text-white" : "text-ink hover:bg-sunken",
              )}
            >
              {l === "en" ? "English" : "اردو"}
            </button>
          ))}
        </div>
      </div>
    </header>
  );
}
