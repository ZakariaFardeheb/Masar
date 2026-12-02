"use client";

import clsx from "clsx";
import { useLocale, useTranslations } from "next-intl";
import { usePathname, useRouter } from "@/i18n/routing";
import { Icon } from "./icon";
import { persistLanguage } from "@/features/auth/actions";

/** FR ⇄ AR switch (keeps the current path). */
export function LanguageSwitcher({ onColor = false, persist = false }: { onColor?: boolean; persist?: boolean }) {
  const t = useTranslations("common");
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const next = locale === "fr" ? "ar" : "fr";
  return (
    <button
      type="button"
      onClick={async () => {
        if (persist) await persistLanguage(next).catch(() => undefined);
        router.replace(pathname, { locale: next });
      }}
      aria-label={t("switchLanguage")}
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-[14px] px-3 py-2.5 text-label-s transition",
        onColor ? "text-white hover:bg-white/10" : "glass text-ink-700 hover:text-ink-900",
      )}
    >
      <Icon name="globe" size={16} />
      <span>{locale === "fr" ? "FR · العربية" : "العربية · FR"}</span>
    </button>
  );
}
