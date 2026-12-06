"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { cx } from "@/components/ui";

export default function AdminLayout({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);
  const [demo, setDemo] = useState<number | null>(null);
  const isLogin = path === "/admin/login";

  useEffect(() => {
    if (isLogin) return;
    api
      .get<{ email: string }>("/admin/me")
      .then((m) => setEmail(m.email))
      .catch(() => router.replace("/admin/login"));
  }, [isLogin, router]);

  useEffect(() => {
    api
      .get<{ demo_mode: boolean; time_compression: number }>("/health")
      .then((h) => setDemo(h.demo_mode ? h.time_compression : null))
      .catch(() => undefined);
  }, []);

  if (isLogin) return <>{children}</>;
  if (!email) return <div className="p-8 text-ink-2">Loading</div>;

  async function signOut() {
    await api.post("/admin/logout");
    router.replace("/admin/login");
  }

  const items = [{ href: "/admin", label: "Board" }, { href: "/admin/analytics", label: "Analytics" }, { href: "/sim", label: "Phones (simulator)" }];
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_1fr]">
      <aside className="border-b border-line bg-surface lg:border-b-0 lg:border-e">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 lg:flex-col lg:items-stretch lg:gap-6 lg:p-5">
          <Link href="/" className="plain" aria-label="Red Connect, public site">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/logo.svg" alt="Red Connect" className="h-9 w-auto" />
          </Link>
          <nav aria-label="Console" className="flex gap-1 lg:flex-col">
            {items.map((i) => (
              <Link key={i.href} href={i.href} className={cx("rounded-control px-3 py-2 font-medium text-ink hover:bg-sunken", path === i.href && "bg-sunken")}>
                {i.label}
              </Link>
            ))}
          </nav>
          <div className="ms-auto min-w-0 max-w-full text-caption text-ink-2 lg:ms-0 lg:mt-auto">
            {demo && (
              <p className="mb-2 inline-block rounded-control bg-amber-tint px-2 py-1 font-semibold text-amber">
                Demo clock: timers run {demo} times faster
              </p>
            )}
            <p className="truncate">{email}</p>
            <button onClick={() => void signOut()} className="mt-1 text-link underline">
              Sign out
            </button>
          </div>
        </div>
      </aside>
      <div className="min-w-0 2xl:max-w-[90rem]">{children}</div>
    </div>
  );
}
