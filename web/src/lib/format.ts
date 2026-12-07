import type { Lang } from "./i18n";

const TZ = "Asia/Karachi";

/** "Tomorrow, 9 am" / "Today, 10 pm" in 12-hour style (UI/UX section 9). Western digits in both languages. */
export function formatWhen(iso: string | null | undefined, lang: Lang, now: Date = new Date()): string {
  if (!iso) return "";
  const d = new Date(iso);
  const dayKey = (x: Date) => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(x);
  const today = dayKey(now);
  const tomorrow = dayKey(new Date(now.getTime() + 86_400_000));
  const k = dayKey(d);
  const time = new Intl.DateTimeFormat("en-US", { timeZone: TZ, hour: "numeric", minute: "2-digit", hour12: true })
    .format(d)
    .replace(":00", "")
    .replace(" AM", " am")
    .replace(" PM", " pm");
  const label =
    k === today
      ? lang === "ur" ? "آج" : "Today"
      : k === tomorrow
        ? lang === "ur" ? "کل" : "Tomorrow"
        : new Intl.DateTimeFormat("en-GB", { timeZone: TZ, weekday: "short", day: "numeric", month: "short" }).format(d);
  return `${label}, ${time}`;
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "";
  return new Intl.DateTimeFormat("en-GB", { timeZone: TZ, day: "numeric", month: "short", year: "numeric" }).format(new Date(iso));
}

export function formatClock(iso: string): string {
  return new Intl.DateTimeFormat("en-US", { timeZone: TZ, hour: "numeric", minute: "2-digit", hour12: true })
    .format(new Date(iso))
    .replace(" AM", " am")
    .replace(" PM", " pm");
}

export function groupName(g: string): string {
  if (g === "Any") return "any blood group";
  if (g === "Unknown") return "blood group not known";
  const sign = g.endsWith("+") ? "positive" : "negative";
  return `${g.slice(0, -1)} ${sign}`;
}
