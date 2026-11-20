"use client";

import { useTranslations } from "next-intl";
import { Link } from "@/i18n/routing";
import { buttonClass, type ButtonSize, type ButtonVariant } from "@/components/shared/button";
import { Dialog, DialogActions, DialogClose } from "@/components/shared/dialog";
import { Field, Toggle } from "@/components/shared/form";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge } from "@/components/shared/primitives";

type TriggerProps = { label: React.ReactNode; variant?: ButtonVariant; size?: ButtonSize };

/**
 * Modal · Change saved — shown after any admin write (plan change, publish, config, flag…).
 * Every write is recorded in the audit log (NF-08), so it links there.
 */
export function SavedDialog({ label, variant = "ghost", size = "m" }: TriggerProps) {
  const t = useTranslations("admin.dialogs.saved");
  return (
    <Dialog title={t("title")} trigger={label} triggerVariant={variant} triggerSize={size} width={480}>
      <span className="w-fit rounded-[18px] bg-success-bg p-3 text-success shadow-glow-success">
        <Icon name="check" size={24} />
      </span>
      <p className="text-body-m text-ink-700">{t("text")}</p>
      <DialogActions>
        <Link href="/admin/audit" className={buttonClass("glass", "m")}>
          {t("audit")}
        </Link>
        <DialogClose variant="primary">{t("done")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Programme form (UC-A3, US-19): source URL and verification date are mandatory. */
export function ProgramFormDialog({ label, variant = "ghost", size = "m" }: TriggerProps) {
  const t = useTranslations("admin.dialogs.program");
  const fields: [string, string, IconName, boolean?][] = [
    [t("institution"), "Université Lyon 1", "building"],
    [t("city"), "Lyon · France", "map-pin"],
    [t("titleField"), "Licence Mathématiques", "file"],
    [t("level"), "L1", "chart"],
    [t("language"), "Français", "globe"],
    [t("langLevel"), "B2", "globe"],
    [t("minAvg"), "12,0 / 20", "chart"],
    [t("streams"), "Maths, Sciences exp., Tech. maths", "check"],
    [t("tuition"), "170", "wallet"],
    [t("fee"), "178", "wallet"],
    [t("deadline"), "15/01/2027", "calendar"],
    [t("intake"), "Septembre 2027", "calendar"],
    [t("source"), "https://www.univ-lyon1.fr/formation/licence-maths", "globe", true],
    [t("verified"), "13/11/2026", "check", true],
  ];
  return (
    <Dialog title={t("title")} trigger={label} triggerVariant={variant} triggerSize={size} width={720}>
      <Badge className="w-fit">{t("mandatory")}</Badge>
      <div className="grid gap-3.5 sm:grid-cols-2">
        {fields.map(([l, v, ic, req]) => (
          <Field key={l} label={req ? `${l} *` : l} defaultValue={v} icon={ic} required={req} />
        ))}
      </div>
      <DialogActions>
        <DialogClose>{t("archive")}</DialogClose>
        <DialogClose variant="glass">{t("draft")}</DialogClose>
        <DialogClose variant="primary">{t("publish")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Correct a city cost (US-21 AC4 — stored as admin_verified, never overwritten by the monthly refresh). */
export function CostEditDialog({
  city,
  label,
  variant = "ghost",
  size = "m",
}: TriggerProps & { city: string }) {
  const t = useTranslations("admin.dialogs.cost");
  return (
    <Dialog
      title={t("title", { city })}
      trigger={label}
      triggerVariant={variant}
      triggerSize={size}
      width={560}
    >
      <Field label={t("housing")} defaultValue="420" icon="wallet" inputMode="numeric" />
      <div className="grid grid-cols-2 gap-3.5">
        <Field label="P10" defaultValue="330" icon="chart" inputMode="numeric" />
        <Field label="P90" defaultValue="560" icon="chart" inputMode="numeric" />
      </div>
      <Field label={t("note")} defaultValue="Crous Grenoble + 3 résidences étudiantes" icon="globe" />
      <p className="flex items-start gap-2 text-body-s text-ink-700">
        <Icon name="shield" size={16} className="mt-0.5 text-success" />
        {t("verifiedNote")}
      </p>
      <DialogActions>
        <DialogClose>{t("cancel")}</DialogClose>
        <DialogClose variant="primary">{t("save")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Trusted sources whitelist (A-22). */
export function TrustedSourcesDialog({
  sources,
  label,
  variant = "glass",
  size = "m",
}: TriggerProps & { sources: { domain: string; scope: string; active: boolean }[] }) {
  const t = useTranslations("admin.dialogs.sources");
  return (
    <Dialog title={t("title")} trigger={label} triggerVariant={variant} triggerSize={size} width={600}>
      <ul className="flex flex-col gap-3">
        {sources.map((s) => (
          <li key={s.domain} className="flex items-center gap-3">
            <Icon name="globe" size={16} className="text-ink-400" />
            <span className="flex-1 text-label-s text-ink-900" dir="ltr">
              {s.domain}
            </span>
            <span className="text-caption text-ink-500">{s.scope}</span>
            <Toggle checked={s.active} label={s.domain} />
          </li>
        ))}
      </ul>
      <DialogActions>
        <button type="button" className={buttonClass("glass", "m")}>
          {t("add")}
        </button>
        <DialogClose variant="primary">{t("done")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}
