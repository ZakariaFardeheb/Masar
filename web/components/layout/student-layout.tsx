import { Suspense } from "react";
import { getTranslations } from "next-intl/server";
import { AppShell } from "@/components/layout/app-shell";
import { PageLoading } from "@/components/shared/page-loading";
import type { Locale } from "@/i18n/routing";
import { api, ApiError } from "@/lib/api";
import { redirect } from "@/i18n/routing";
import { cookies } from "next/headers";
import type { Me } from "@/lib/api-types";

/** Signed-in student area (S4–S9): glass sidebar + content. The plan cookie is per-user, so it streams. */
export default function StudentLayout({ children, locale }: { children: React.ReactNode; locale: Locale }) {
  return (
    <Suspense fallback={<PageLoading />}>
      <StudentShell locale={locale}>{children}</StudentShell>
    </Suspense>
  );
}

async function StudentShell({ children, locale }: { children: React.ReactNode; locale: Locale }) {
  const jar = await cookies();
  if (!jar.get("masar_access_token")?.value) {
    redirect({ href: "/sign-in", locale });
  }

  const [meResult, t] = await Promise.all([
    api.me().catch((error: unknown): ApiError | Me => error instanceof ApiError
      ? error
      : new ApiError(503, "API_UNAVAILABLE", "The account service is unavailable.")),
    getTranslations("nav"),
  ]);

  if (meResult instanceof ApiError && (meResult.status === 404 || meResult.code === "NOT_FOUND")) {
    redirect({ href: "/onboarding/about", locale });
  }

  const me =
    meResult instanceof ApiError
      ? { full_name: "Masar Student", wilaya: "", plan: "free" as const }
      : meResult;
  const plan = me.plan;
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
