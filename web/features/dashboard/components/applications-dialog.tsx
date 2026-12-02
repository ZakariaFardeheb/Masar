"use client";

import { useTranslations } from "next-intl";
import { Link } from "@/i18n/routing";
import type { DeadlineItem } from "@/lib/api-types";
import { Badge } from "@/components/shared/primitives";
import { Dialog, DialogActions, DialogClose } from "@/components/shared/dialog";

const STATUS_TONE = {
  not_started: "neutral",
  preparing: "warning",
  submitted: "success",
  accepted: "success",
  refused: "danger",
} as const;

export function ApplicationsDialog({
  applications,
  locale,
}: {
  applications: DeadlineItem[];
  locale: string;
}) {
  const t = useTranslations("dashboard");
  return (
    <Dialog
      title={t("deadlines.title")}
      trigger={t("deadlines.seeAll")}
      triggerVariant="unstyled"
      triggerClassName="text-label-s text-brand-600 hover:text-brand-700"
      width={760}
    >
      <ul className="-mt-2">
        {applications.map((application) => (
          <li key={application.application_id} className="border-t border-surface-line first:border-t-0">
            <Link
              href={`/programmes/${application.program_id}`}
              className="flex items-center gap-4 py-3.5 transition hover:opacity-80"
            >
              <span className="min-w-0 flex-1">
                <span className="block truncate text-label-m text-ink-900">{application.institution}</span>
                <span className="block truncate text-body-s text-ink-500">{application.program}</span>
                <span className="mt-1 block text-caption text-ink-500">
                  {application.deadline
                    ? new Date(application.deadline).toLocaleDateString(locale, { day: "numeric", month: "short", year: "numeric" })
                    : t("deadlines.noDeadline")}
                </span>
              </span>
              <span className="hidden w-40 flex-col gap-1.5 sm:flex">
                <span className="text-caption text-ink-500">{t("deadlines.ready", { n: application.file_ready })}</span>
                <span className="h-2 overflow-hidden rounded-full bg-surface-line">
                  <span className="block h-full rounded-full bg-brand-600" style={{ width: `${application.file_ready}%` }} />
                </span>
              </span>
              <Badge tone={STATUS_TONE[application.status]}>{t(`status.${application.status}`)}</Badge>
            </Link>
          </li>
        ))}
      </ul>
      <DialogActions>
        <DialogClose variant="primary">{t("deadlines.close")}</DialogClose>
      </DialogActions>
    </Dialog>
  );
}
