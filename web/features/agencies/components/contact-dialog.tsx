"use client";

import { useTranslations } from "next-intl";
import { Dialog, DialogActions, DialogClose } from "@/components/shared/dialog";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge } from "@/components/shared/primitives";
import type { Agency } from "@/lib/api-types";


/** Modal · Agency contacts (US-15 AC4, GET /agencies/{id} — logged). */
export function AgencyContactDialog({
  agency,
  label = undefined,
}: {
  agency: Agency;
  label?: React.ReactNode;
}) {
  const t = useTranslations("dialogs.contact");
  const rows: { icon: IconName; k: string; v: string }[] = [
    { icon: "map-pin", k: t("office"), v: agency.contacts.address },
    { icon: "mail", k: t("email"), v: agency.contacts.email },
    { icon: "calendar", k: t("hours"), v: agency.contacts.hours },
    { icon: "wallet", k: t("fullFile"), v: agency.contacts.full_file },
  ];
  return (
    <Dialog title={agency.name} trigger={<>{label ?? t("cta")}</>} triggerVariant="primary" triggerSize="m">
      <Badge tone="success" className="w-fit">
        {t("verified", { n: agency.trust_score })}
      </Badge>
      {rows.map((r) => (
        <div key={r.k} className="flex items-center gap-3">
          <span className="rounded-xl bg-brand-50 p-2 text-brand-600">
            <Icon name={r.icon} size={18} />
          </span>
          <span>
            <span className="block text-caption text-ink-500">{r.k}</span>
            <bdi className="block text-label-s text-ink-900">{r.v}</bdi>
          </span>
        </div>
      ))}
      <p className="flex items-start gap-2 text-caption text-ink-500">
        <Icon name="info" size={16} className="text-ink-400" />
        {t("note")}
      </p>
      <DialogActions>
        <DialogClose>{t("close")}</DialogClose>
        <DialogClose
          variant="primary"
          onClick={() =>
            navigator.clipboard?.writeText(
              `${agency.name}\n${agency.contacts.address}\n${agency.contacts.email}`,
            )
          }
        >
          {t("copy")}
        </DialogClose>
      </DialogActions>
    </Dialog>
  );
}
