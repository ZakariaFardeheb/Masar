"use client";

import clsx from "clsx";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/routing";
import { Logo } from "@/components/shared/brand";
import { LanguageSwitcher } from "@/components/shared/language-switcher";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge, GlowOrbs } from "@/components/shared/primitives";
import type { Plan } from "@/lib/api-types";

type NavItem = {
  href: string;
  icon: IconName;
  key: string;
  match?: (p: string) => boolean;
  trailing?: IconName;
};

const STUDENT_NAV: NavItem[] = [
  { href: "/dashboard", icon: "grid", key: "dashboard" },
  { href: "/programmes", icon: "compass", key: "programmes", match: (p) => p.startsWith("/programmes") },
  { href: "/compare", icon: "sliders", key: "compare" },
  { href: "/file", icon: "file", key: "file", match: (p) => p === "/file" },
  { href: "/file/letter", icon: "pen", key: "letter" },
  { href: "/agencies", icon: "building", key: "agencies", match: (p) => p.startsWith("/agencies") },
  { href: "/plans", icon: "star", key: "plans" },
  { href: "/profile", icon: "user", key: "profile" },
];

const ADMIN_NAV: NavItem[] = [
  { href: "/admin", icon: "grid", key: "dashboard", match: (p) => p === "/admin" },
  {
    href: "/admin/imports/im-47",
    icon: "upload",
    key: "import",
    match: (p) => p.startsWith("/admin/imports"),
  },
  { href: "/admin/programmes", icon: "compass", key: "programmes" },
  { href: "/admin/costs", icon: "wallet", key: "costs" },
  { href: "/admin/rules", icon: "file", key: "checklists", match: (p) => p === "/admin/rules" },
  { href: "/admin/rules#matching", icon: "sliders", key: "matching", match: () => false },
  { href: "/admin/agencies", icon: "building", key: "agencies" },
  { href: "/admin/students", icon: "user", key: "students" },
  { href: "/admin/audit", icon: "database", key: "audit" },
];

export function AppShell({
  area,
  plan,
  user,
  children,
}: {
  area: "student" | "admin";
  plan?: Plan;
  user: { name: string; subtitle: string; initials: string };
  children: React.ReactNode;
}) {
  const t = useTranslations(area === "student" ? "nav" : "admin.nav");
  const tc = useTranslations("common");
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const items = area === "student" ? STUDENT_NAV : ADMIN_NAV;
  const premium = plan === "premium";

  const sidebar = (
    <nav aria-label={tc("mainNav")} className="flex h-full flex-col gap-1">
      <div className="pb-6 ps-2">
        <Logo
          href={area === "student" ? "/dashboard" : "/admin"}
          badge={area === "admin" ? <Badge tone="neutral">Admin</Badge> : undefined}
        />
      </div>
      {area === "student" && <p className="eyebrow pb-1 ps-3 text-ink-400">{t("section")}</p>}
      {items.map((it) => {
        const active = it.match ? it.match(pathname) : pathname === it.href;
        const trailing: IconName | undefined =
          area === "student" && it.key === "agencies" ? (premium ? "star" : "lock") : undefined;
        return (
          <Link
            key={it.key}
            href={it.href}
            onClick={() => setOpen(false)}
            aria-current={active ? "page" : undefined}
            className={clsx(
              "flex items-center gap-3 rounded-[12px] px-3 py-2.5 text-label-s transition duration-200 ease-smooth",
              active ? "bg-brand-600 text-white shadow-glow" : "text-ink-700 hover:bg-white/70",
            )}
          >
            <Icon name={it.icon} size={18} className={active ? "text-white" : "text-ink-500"} />
            <span className="flex-1">{t(it.key as never)}</span>
            {trailing && (
              <Icon name={trailing} size={14} className={active ? "text-white" : "text-ink-400"} />
            )}
          </Link>
        );
      })}
      <div className="flex-1" />
      {area === "student" && (
        <div className="flex flex-col gap-2 rounded-[18px] bg-brand-gradient-soft p-3.5 text-white shadow-glow-soft">
          <p className="flex items-center gap-1.5 text-label-s">
            <Icon name="star" size={14} />
            {premium ? t("planPremium") : t("planStandard")}
          </p>
          <p className="text-caption opacity-85">{premium ? t("planPremiumHint") : t("planStandardHint")}</p>
          <Link
            href="/plans"
            className="glass-on-color inline-flex w-fit items-center gap-1.5 rounded-full px-3 py-[7px] text-label-s transition hover:bg-white/30"
          >
            {t("seePlans")}
            <Icon name="arrow-right" size={14} />
          </Link>
        </div>
      )}
      <div className="flex items-center gap-2.5 px-2 py-3">
        <Link
          href={area === "student" ? "/profile" : "/admin"}
          className="flex size-9 items-center justify-center rounded-full bg-brand-gradient-soft text-label-s text-white"
          aria-label={tc("profile")}
        >
          {user.initials}
        </Link>
        <div className="min-w-0 flex-1">
          <p className="truncate text-label-s text-ink-900">{user.name}</p>
          <p className="truncate text-caption text-ink-500">{user.subtitle}</p>
        </div>
        <Link href="/" aria-label={tc("logout")} className="text-ink-400 transition hover:text-ink-900">
          <Icon name="logout" size={18} />
        </Link>
      </div>
    </nav>
  );

  return (
    <div className="relative min-h-screen">
      <GlowOrbs />
      <div className="relative flex min-h-screen">
        <aside className="glass sticky top-0 hidden h-screen w-[248px] shrink-0 rounded-none border-y-0 border-s-0 px-4 pb-5 pt-6 lg:block">
          {sidebar}
        </aside>

        {/* Mobile header + drawer */}
        <div className="glass fixed inset-x-0 top-0 z-30 flex items-center justify-between rounded-none border-x-0 border-t-0 px-4 py-3 lg:hidden">
          <Logo href={area === "student" ? "/dashboard" : "/admin"} size={28} />
          <div className="flex items-center gap-2">
            {area === "student" && <LanguageSwitcher persist />}
            <button
              type="button"
              onClick={() => setOpen(true)}
              aria-label={tc("openMenu")}
              className="glass rounded-[14px] p-2.5 text-ink-900"
            >
              <Icon name="menu" size={20} />
            </button>
          </div>
        </div>
        {open && (
          <div className="fixed inset-0 z-40 lg:hidden">
            <div
              className="absolute inset-0 animate-fade-in bg-ink-900/30 backdrop-blur-sm"
              onClick={() => setOpen(false)}
            />
            <aside className="absolute inset-y-0 start-0 w-[272px] animate-dialog-in bg-white px-4 pb-5 pt-6 shadow-glass">
              {sidebar}
            </aside>
          </div>
        )}

        <main className="min-w-0 flex-1 px-4 pb-16 pt-20 sm:px-6 lg:px-9 lg:pb-10 lg:pt-7">{children}</main>
      </div>
    </div>
  );
}
