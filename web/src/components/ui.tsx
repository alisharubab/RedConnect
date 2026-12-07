"use client";

import { forwardRef, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type TextareaHTMLAttributes } from "react";
import { GROUPS, type Group, type ShownGroup, type Urgency } from "@/lib/api";
import { groupName } from "@/lib/format";
import { useI18n } from "@/lib/i18n";

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}

// ---------------------------------------------------------------- buttons

type Variant = "blood" | "standard" | "outline" | "quiet";
const VARIANTS: Record<Variant, string> = {
  blood: "bg-blood text-white hover:bg-blood-hover",
  standard: "bg-ink text-white hover:bg-ink-2",
  outline: "border border-ink text-ink bg-transparent hover:bg-sunken",
  quiet: "text-ink hover:bg-sunken",
};

export const Button = forwardRef<
  HTMLButtonElement,
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; block?: boolean; busy?: boolean }
>(function Button({ variant = "standard", block, busy, className, children, disabled, ...rest }, ref) {
  return (
    <button
      ref={ref}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={cx(
        "btn inline-flex min-h-11 items-center justify-center gap-2 rounded-control px-5 py-2.5 font-medium transition-colors md:min-h-10",
        "disabled:cursor-not-allowed disabled:opacity-50",
        VARIANTS[variant],
        block && "w-full",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
});

export function LinkButton({
  href,
  variant = "standard",
  block,
  children,
  className,
}: {
  href: string;
  variant?: Variant;
  block?: boolean;
  children: ReactNode;
  className?: string;
}) {
  return (
    <a
      href={href}
      className={cx(
        "btn inline-flex min-h-11 items-center justify-center gap-2 rounded-control px-5 py-2.5 font-medium transition-colors md:min-h-10",
        VARIANTS[variant],
        block && "w-full",
        className,
      )}
      style={{ color: variant === "blood" || variant === "standard" ? "#fff" : undefined }}
    >
      {children}
    </a>
  );
}

// ---------------------------------------------------------------- inputs

const INPUT = "w-full rounded-control border border-line bg-sunken px-3.5 py-2.5 text-ink focus:bg-surface min-h-11 md:min-h-10";

export const TextInput = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(function TextInput(
  { className, ...rest },
  ref,
) {
  return <input ref={ref} dir="auto" className={cx(INPUT, className)} {...rest} />;
});

export const TextArea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function TextArea(
  { className, ...rest },
  ref,
) {
  return <textarea ref={ref} dir="auto" className={cx(INPUT, "resize-y leading-relaxed", className)} {...rest} />;
});

export function Label({ htmlFor, children, hint }: { htmlFor?: string; children: ReactNode; hint?: string }) {
  return (
    <label htmlFor={htmlFor} className="block">
      <span className="block font-medium">{children}</span>
      {hint && <span className="mt-0.5 block text-caption text-ink-2">{hint}</span>}
    </label>
  );
}

export function Segmented<T extends string>({
  value,
  onChange,
  options,
  label,
}: {
  value: T | null;
  onChange: (v: T) => void;
  options: { value: T; label: string }[];
  label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap gap-2">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={value === o.value}
          onClick={() => onChange(o.value)}
          className={cx(
            "min-h-11 rounded-control border px-4 py-2 font-medium md:min-h-10",
            value === o.value ? "border-ink bg-ink text-white" : "border-line bg-surface text-ink hover:bg-sunken",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- blood-group tile (6.1)

const ABO = {
  O: { fill: "bg-grp-o text-white", tint: "bg-grp-o-tint border-grp-o text-ink" },
  A: { fill: "bg-grp-a text-ink", tint: "bg-grp-a-tint border-grp-a text-ink" },
  B: { fill: "bg-grp-b text-white", tint: "bg-grp-b-tint border-grp-b text-ink" },
  AB: { fill: "bg-grp-ab text-white", tint: "bg-grp-ab-tint border-grp-ab text-ink" },
} as const;

export function aboOf(g: ShownGroup): keyof typeof ABO | null {
  return g === "Any" || g === "Unknown" ? null : (g.slice(0, -1) as keyof typeof ABO);
}

const TILE_SIZE: Record<number, string> = {
  28: "h-7 min-w-7 px-1 text-[0.8125rem]",
  44: "h-11 min-w-11 px-1.5 text-[1.0625rem]",
  72: "h-[4.5rem] min-w-[4.5rem] px-2 text-[1.75rem]",
  120: "h-[7.5rem] min-w-[7.5rem] px-3 text-[3rem]",
};

export function BloodTile({ group, size = 44, className }: { group: ShownGroup; size?: 28 | 44 | 72 | 120; className?: string }) {
  const positive = group.endsWith("+");
  const key = aboOf(group);
  const abo = key ? ABO[key] : null;
  return (
    <span
      role="img"
      aria-label={groupName(group)}
      dir="ltr"
      className={cx(
        "inline-flex shrink-0 items-center justify-center rounded-tile font-display font-bold leading-none",
        TILE_SIZE[size],
        !abo ? "border-2 border-dashed border-ink-2 bg-surface text-ink" : positive ? abo.fill : cx("border-2", abo.tint),
        className,
      )}
    >
      {group === "Unknown" ? "?" : group}
    </span>
  );
}

export function GroupPicker({ value, onChange }: { value: Group | null; onChange: (g: Group) => void }) {
  return (
    <div role="radiogroup" aria-label="Blood group" className="grid grid-cols-4 gap-2 sm:max-w-md">
      {GROUPS.map((g) => (
        <button
          key={g}
          type="button"
          role="radio"
          aria-checked={value === g}
          aria-label={groupName(g)}
          onClick={() => onChange(g)}
          className={cx(
            "flex min-h-14 items-center justify-center rounded-panel border p-1.5",
            value === g ? "border-ink bg-surface ring-2 ring-ink" : "border-line bg-surface hover:bg-sunken",
          )}
        >
          <BloodTile group={g} size={44} className="pointer-events-none" />
        </button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- status chip

export function UrgencyChip({ urgency }: { urgency: Urgency }) {
  const { t } = useI18n();
  const style =
    urgency === "critical"
      ? "bg-blood-tint text-blood"
      : urgency === "urgent"
        ? "bg-amber-tint text-amber"
        : "bg-sunken text-ink-2";
  return <span className={cx("chip inline-flex items-center rounded-full px-3 py-0.5 text-caption font-semibold", style)}>{t(`urg.${urgency}`)}</span>;
}

export function StatusChip({ status }: { status: string }) {
  const { t } = useI18n();
  const tone =
    status === "covered" ? "bg-green-tint text-green" : status === "pending_review" ? "bg-amber-tint text-amber" : "bg-sunken text-ink-2";
  const key = `status.${status}` as const;
  return (
    <span className={cx("chip inline-flex items-center rounded-full px-3 py-0.5 text-caption font-semibold", tone)}>
      {t(key as never)}
    </span>
  );
}

// ---------------------------------------------------------------- bag meter (6.2)

function Bag({ state }: { state: "empty" | "accepted" | "donated" }) {
  // 24x30 bag outline: hatched = accepted, solid green = donated. Distinguishable without colour.
  return (
    <svg width="26" height="32" viewBox="0 0 26 32" aria-hidden="true" className="shrink-0">
      <defs>
        <pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="5" stroke="#566070" strokeWidth="2" />
        </pattern>
      </defs>
      <path d="M9 2h8v3h3.5A2.5 2.5 0 0 1 23 7.5v18a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4v-18A2.5 2.5 0 0 1 5.5 5H9z"
        fill={state === "donated" ? "#1f7a56" : state === "accepted" ? "url(#hatch)" : "#fff"}
        stroke={state === "donated" ? "#1f7a56" : "#566070"} strokeWidth="1.6" className={state === "donated" ? "bag-fill" : undefined} />
    </svg>
  );
}

export function BagMeter({
  needed,
  covered,
  onTheWay = 0,
  showText = true,
}: {
  needed: number;
  covered: number;
  onTheWay?: number;
  showText?: boolean;
}) {
  const { t } = useI18n();
  const shown = Math.min(needed, 6);
  const bags = Array.from({ length: shown }, (_, i) => (i < covered ? "donated" : i < covered + onTheWay ? "accepted" : "empty"));
  const text =
    t("track.bagsText", { n: covered, total: needed }) + (onTheWay > 0 ? `, ${t("track.onTheWay", { n: onTheWay })}` : "");
  return (
    <div>
      <div className="flex items-center gap-1" role="img" aria-label={text}>
        {bags.map((b, i) => (
          <Bag key={i} state={b as "empty" | "accepted" | "donated"} />
        ))}
        {needed > 6 && <span className="ms-1 text-caption text-ink-2">+{needed - 6}</span>}
      </div>
      {showText && (
        <p className="mt-1 text-caption text-ink-2" aria-live="polite">
          {text}
        </p>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- misc

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cx("skeleton", className)} />;
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "error"; children: ReactNode }) {
  const style =
    tone === "error" ? "bg-blood-tint text-ink" : tone === "warn" ? "bg-amber-tint text-ink" : "bg-sunken text-ink";
  return (
    <p role={tone === "error" ? "alert" : "status"} className={cx("rounded-panel px-4 py-3", style)}>
      {children}
    </p>
  );
}
