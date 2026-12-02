import { cookies } from "next/headers";
import { Suspense } from "react";
import { setRequestLocale } from "next-intl/server";
import { redirect, type Locale } from "@/i18n/routing";
import { ApiError, apiRequest, USE_MOCKS } from "@/lib/api";
import AdminLayout from "@/components/layout/admin-layout";
import { PageLoading } from "@/components/shared/page-loading";

export default async function Layout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale as Locale);
  return (
    <Suspense fallback={<PageLoading />}>
      <AdminGate locale={locale as Locale}>{children}</AdminGate>
    </Suspense>
  );
}

async function AdminGate({ children, locale }: { children: React.ReactNode; locale: Locale }) {
  const jar = await cookies();
  if (!jar.get("masar_access_token")?.value) {
    redirect({
      href: { pathname: "/sign-in", query: { auth: "required", next: "/admin" } },
      locale: locale as Locale,
    });
  }
  if (!USE_MOCKS) {
    try {
      await apiRequest("/admin/stats");
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 404)) {
        redirect({
          href: { pathname: "/sign-in", query: { auth: "required", next: "/admin" } },
          locale: locale as Locale,
        });
      }
      if (error instanceof ApiError && error.status === 403) {
        redirect({ href: "/dashboard", locale: locale as Locale });
      }
      if (error instanceof ApiError && error.status === 503) {
        // In mock fallback mode the admin pages contain fixture data only.
        return <AdminLayout locale={locale as Locale}>{children}</AdminLayout>;
      }
      throw error;
    }
  }
  return <AdminLayout locale={locale as Locale}>{children}</AdminLayout>;
}
