import { Suspense } from "react";
import { getTranslations } from "next-intl/server";
import { redirect, type Locale } from "@/i18n/routing";
import { AppShell } from "@/components/layout/app-shell";
import { PageLoading } from "@/components/shared/page-loading";

/** Admin area (AD1–AD8) — French only (plan NF-03), desktop-first. */
export default function AdminLayout({ children, locale }: { children: React.ReactNode; locale: Locale }) {
  if (locale !== "fr") redirect({ href: "/admin", locale: "fr" });
  // The sidebar reads the current path (active item), which is runtime data on dynamic routes.
  return (
    <Suspense fallback={<PageLoading />}>
      <AdminShell>{children}</AdminShell>
    </Suspense>
  );
}

async function AdminShell({ children }: { children: React.ReactNode }) {
  const t = await getTranslations("admin.nav");
  return (
    <AppShell area="admin" user={{ name: "Nadia", subtitle: t("role"), initials: "N" }}>
      {children}
    </AppShell>
  );
}
