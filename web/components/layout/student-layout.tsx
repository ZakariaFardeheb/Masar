import { Suspense } from "react";
import { getTranslations } from "next-intl/server";
import { AppShell } from "@/components/layout/app-shell";
import { PageLoading } from "@/components/shared/page-loading";
import type { Locale } from "@/i18n/routing";
import { api } from "@/lib/api";
import { currentPlan } from "@/lib/plan";

/** Signed-in student area (S4–S9): glass sidebar + content. The plan cookie is per-user, so it streams. */
export default function StudentLayout({ children }: { children: React.ReactNode; locale: Locale }) {
  return (
    <Suspense fallback={<PageLoading />}>
      <StudentShell>{children}</StudentShell>
    </Suspense>
  );
}

async function StudentShell({ children }: { children: React.ReactNode }) {
  const [me, plan, t] = await Promise.all([api.me(), currentPlan(), getTranslations("nav")]);
  const initials = me.full_name
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return (
    <AppShell
      area="student"
      plan={plan}
      user={{ name: me.full_name, subtitle: t("userSubtitle", { wilaya: me.wilaya }), initials }}
    >
      {children}
    </AppShell>
  );
}
