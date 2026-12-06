import type { Metadata, Viewport } from "next";
import { Familjen_Grotesk, Noto_Nastaliq_Urdu, Public_Sans } from "next/font/google";
import { cookies } from "next/headers";
import type { ReactNode } from "react";
import { Header } from "@/components/header";
import { LangProvider } from "@/lib/i18n";
import { LANG_COOKIE, type Lang } from "@/lib/lang";
import "./globals.css";

const familjen = Familjen_Grotesk({ subsets: ["latin"], weight: ["500", "600", "700"], variable: "--font-familjen", display: "swap" });
const publicSans = Public_Sans({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-public", display: "swap" });
const nastaliq = Noto_Nastaliq_Urdu({ subsets: ["arabic"], weight: ["400", "600"], variable: "--font-nastaliq", display: "swap" });

export const metadata: Metadata = {
  title: { default: "Red Connect", template: "%s | Red Connect" },
  description: "Blood requests and donors for Islamabad and Rawalpindi. Describe the need in one message.",
};
export const viewport: Viewport = { themeColor: "#F4F6F8", width: "device-width", initialScale: 1 };

export default async function RootLayout({ children }: { children: ReactNode }) {
  const store = await cookies();
  const lang: Lang = store.get(LANG_COOKIE)?.value === "ur" ? "ur" : "en";
  return (
    <html lang={lang} dir={lang === "ur" ? "rtl" : "ltr"} className={`${familjen.variable} ${publicSans.variable} ${nastaliq.variable}`}>
      <body>
        <LangProvider initial={lang}>
          <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:m-2 focus:rounded-control focus:bg-surface focus:p-3">
            Skip to content
          </a>
          <Header />
          <main id="main">{children}</main>
        </LangProvider>
      </body>
    </html>
  );
}
