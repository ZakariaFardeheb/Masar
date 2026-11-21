import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { LanguageSwitcher } from "@/components/shared/language-switcher";
import { Icon } from "@/components/shared/icon";

/** Top bar of every app page: title + subtitle, page actions, search, language, notifications. */
export async function PageHeader({
  title,
  subtitle,
  actions,
  area = "student",
}: {
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
  area?: "student" | "admin";
}) {
  const t = await getTranslations("common");
  return (
    <header className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div className="min-w-0 flex-1">
        <h1 className="text-h1 text-ink-900">{title}</h1>
        {subtitle && <p className="mt-1 text-body-m text-ink-500">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap items-center gap-2.5 lg:shrink-0 lg:flex-nowrap">
        {actions}
        {area === "student" && (
          <>
            <Link
              href="/programmes"
              className="glass hidden items-center gap-1.5 rounded-[14px] px-3 py-2.5 text-body-s text-ink-400 transition hover:text-ink-700 sm:inline-flex"
            >
              <Icon name="search" size={18} />
              {t("searchProgrammes")}
            </Link>
            <span className="hidden lg:inline-flex">
              <LanguageSwitcher persist />
            </span>
            <Link
              href="/dashboard"
              aria-label={t("notifications")}
              className="glass relative hidden rounded-[14px] p-2.5 text-ink-900 lg:inline-flex"
            >
              <Icon name="bell" size={18} />
              <span className="absolute end-2 top-2 size-2 rounded-full bg-danger" />
            </Link>
          </>
        )}
      </div>
    </header>
  );
}
