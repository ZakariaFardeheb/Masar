"use client";

import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/routing";
import { Dialog, DialogActions, DialogClose } from "@/components/shared/dialog";
import { Icon } from "@/components/shared/icon";


/** Modal · Delete account (US-05 AC2, DELETE /me). */
export function DeleteAccountDialog() {
  const t = useTranslations("dialogs.delete");
  const router = useRouter();
  return (
    <Dialog
      title={t("title")}
      width={520}
      triggerVariant="unstyled"
      triggerClassName="inline-flex w-full items-center justify-center gap-2 rounded-full border border-danger/30 bg-danger-bg px-4 py-[11px] text-label-s text-danger transition hover:bg-danger/10"
      trigger={
        <>
          <Icon name="x" size={16} />
          {t("trigger")}
        </>
      }
    >
      <span className="w-fit rounded-[18px] bg-danger-bg p-3 text-danger">
        <Icon name="alert" size={24} />
      </span>
      <p className="text-body-m text-ink-700">{t("text")}</p>
      <DialogActions>
        <DialogClose variant="glass">{t("keep")}</DialogClose>
        <DialogClose variant="danger" onClick={() => router.push("/")}>
          {t("confirm")}
        </DialogClose>
      </DialogActions>
    </Dialog>
  );
}

/** Modal · Download my data (US-05 data rights). */
export function DataExportDialog({ email }: { email: string }) {
  const t = useTranslations("dialogs.export");
  return (
    <Dialog
      title={t("title")}
      trigger={t("trigger")}
      triggerVariant="glass"
      triggerClassName="w-full"
      width={480}
    >
      <span className="w-fit rounded-[18px] bg-brand-50 p-3 text-brand-600 shadow-glow-soft">
        <Icon name="mail" size={24} />
      </span>
      <p className="text-body-m text-ink-700">{t("text", { email })}</p>
      <DialogActions>
        <DialogClose variant="primary">{t("done")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}
