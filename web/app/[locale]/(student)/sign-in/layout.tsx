import { setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import AuthLayout from "@/features/auth/components/auth-layout";

export default async function Layout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale as Locale);
  return <AuthLayout locale={locale as Locale}>{children}</AuthLayout>;
}
