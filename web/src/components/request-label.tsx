"use client";

import type { ReactNode } from "react";
import type { BoardItem } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { BagMeter, BloodTile, UrgencyChip } from "./ui";

export function ago(minutes: number, t: ReturnType<typeof useI18n>["t"]): string {
  if (minutes < 2) return t("board.justNow");
  if (minutes < 60) return t("board.ago.min", { n: minutes });
  return t("board.ago.hr", { n: Math.floor(minutes / 60) });
}

/** The standard way to show a request in lists and on the live board (UI/UX 6.3). One container, no inner cards. */
export function RequestLabel({ item, footer }: { item: BoardItem; footer?: ReactNode }) {
  const { t } = useI18n();
  const place = [item.area, item.city].filter(Boolean).join(", ");
  return (
    <article className="rounded-panel border border-line bg-surface p-4">
      <div className="flex gap-3">
        <BloodTile group={item.blood_group} size={72} />
        <div className="min-w-0 flex-1">
          <h3 className="text-h6 font-semibold">{place || "Islamabad"}</h3>
          <p className="mt-0.5 text-caption text-ink-2">
            {ago(item.age_minutes, t)}
            {item.sample ? `. ${t("board.sample")}` : ""}
          </p>
          <div className="mt-2">
            <UrgencyChip urgency={item.urgency} />
          </div>
        </div>
      </div>
      <div className="mt-3 border-t border-line pt-3">
        <BagMeter needed={item.units_needed} covered={item.units_covered} />
      </div>
      {footer}
    </article>
  );
}
