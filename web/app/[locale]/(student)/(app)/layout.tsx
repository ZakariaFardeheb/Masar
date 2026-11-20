import { setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import StudentLayout from "@/components/layout/student-layout";

export default async function Layout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale as Locale);
  return <StudentLayout locale={locale as Locale}>{children}</StudentLayout>;
}
