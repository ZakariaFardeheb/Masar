"use client";

import { useLocale, useTranslations } from "next-intl";
import { usePathname, useRouter } from "@/i18n/routing";
import { Segmented } from "@/components/shared/form";

/** Interface language — switching it also switches the UI right away. */
export function LanguageChoice() {
  const t = useTranslations("onboarding.about");
  const locale = useLocale() as "fr" | "ar";
  const router = useRouter();
  const pathname = usePathname();
  return (
    <div className="flex flex-col gap-2">
      <span className="text-label-s text-ink-700">{t("language")}</span>
      <Segmented
        name={t("language")}
        value={locale}
        onChange={(v) => router.replace(pathname, { locale: v })}
        options={[
          { value: "fr", label: "Français" },
          { value: "ar", label: "العربية" },
        ]}
      />
    </div>
  );
}
