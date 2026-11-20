import { setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import OnboardingShell from "@/features/onboarding/components/onboarding-shell";

export default async function Layout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale as Locale);
  return <OnboardingShell locale={locale as Locale}>{children}</OnboardingShell>;
}
