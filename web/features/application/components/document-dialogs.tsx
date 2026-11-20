"use client";

import clsx from "clsx";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { Dialog, DialogActions, DialogClose } from "@/components/shared/dialog";
import type { ButtonSize, ButtonVariant } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";

type TriggerProps = {
  label: React.ReactNode;
  variant?: ButtonVariant | "unstyled";
  size?: ButtonSize;
  className?: string;
};

/** Modal · Upload a document (US-10, POST /documents → check job). */
export function UploadDocumentDialog({ label, variant = "primary", size = "m", className }: TriggerProps) {
  const t = useTranslations("dialogs.upload");
  const types = ["transcript", "passport", "tcf"] as const;
  const [type, setType] = useState<(typeof types)[number]>("transcript");
  return (
    <Dialog
      title={t("title")}
      trigger={label}
      triggerVariant={variant}
      triggerSize={size}
      triggerClassName={className}
    >
      <div className="flex flex-wrap gap-2" role="radiogroup" aria-label={t("type")}>
        {types.map((k) => (
          <button
            key={k}
            type="button"
            role="radio"
            aria-checked={type === k}
            onClick={() => setType(k)}
            className={clsx(
              "rounded-full px-3.5 py-2 text-label-s transition",
              type === k ? "bg-ink-900 text-white" : "bg-surface-bg text-ink-700",
            )}
          >
            {t(`types.${k}`)}
          </button>
        ))}
      </div>
      <label className="flex cursor-pointer flex-col items-center gap-2.5 rounded-[22px] border-[1.5px] border-dashed border-brand-400 bg-brand-50/60 px-5 py-8 text-center transition hover:bg-brand-50">
        <span className="rounded-[18px] bg-brand-gradient-soft p-3.5 text-white shadow-glow">
          <Icon name="upload" size={24} />
        </span>
        <span className="text-label-m text-ink-900">{t("drop")}</span>
        <span className="text-body-s text-ink-500">{t("hint")}</span>
        <input type="file" accept=".pdf,.jpg,.jpeg,.png" className="sr-only" />
      </label>
      <p className="flex items-start gap-2 text-body-s text-ink-700">
        <Icon name="sparkle" size={16} className="mt-0.5 text-brand-600" />
        {t("checks")}
      </p>
      <DialogActions>
        <DialogClose>{t("cancel")}</DialogClose>
        <DialogClose variant="primary">{t("submit")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Document preview (opened through a 10-minute signed URL). */
export function DocPreviewDialog({ label, fields }: { label: React.ReactNode; fields: [string, string][] }) {
  const t = useTranslations("dialogs.preview");
  return (
    <Dialog title={t("title")} trigger={label} triggerVariant="ghost">
      <div className="flex h-[180px] flex-col items-center justify-center gap-2 rounded-[18px] border border-surface-line bg-surface-bg">
        <Icon name="file" size={36} className="text-ink-400" />
        <span className="text-caption text-ink-500">{t("signed")}</span>
      </div>
      {fields.map(([k, v]) => (
        <div key={k} className="flex items-center justify-between text-body-s">
          <span className="text-ink-500">{k}</span>
          <span className="flex items-center gap-1.5 text-label-s text-ink-900">
            {v}
            <Icon name="check" size={14} className="text-success" />
          </span>
        </div>
      ))}
      <DialogActions>
        <DialogClose variant="glass">{t("replace")}</DialogClose>
        <DialogClose variant="primary">{t("close")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Certified translations (S-42 reminder). */
export function TranslationInfoDialog({ label }: { label: React.ReactNode }) {
  const t = useTranslations("dialogs.translation");
  return (
    <Dialog title={t("title")} trigger={label} triggerVariant="ghost" width={520}>
      <p className="text-body-m text-ink-700">{t("text")}</p>
      <ul className="flex flex-col gap-2">
        {(["i1", "i2", "i3"] as const).map((k) => (
          <li key={k} className="flex items-center gap-2 text-body-s text-ink-700">
            <Icon name="check" size={16} className="text-brand-600" />
            {t(k)}
          </li>
        ))}
      </ul>
      <DialogActions>
        <DialogClose variant="primary">{t("ok")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}
