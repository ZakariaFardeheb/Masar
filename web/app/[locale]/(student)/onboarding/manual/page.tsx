import { Suspense } from "react";
import { setRequestLocale } from "next-intl/server";
import { PageLoading } from "@/components/shared/page-loading";
import type { Locale } from "@/i18n/routing";
import ManualProfilePage from "@/features/onboarding/components/manual-profile-page";

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ error?: string }>;
}) {
  setRequestLocale((await params).locale as Locale);
  return (
    <Suspense fallback={<PageLoading />}>
      <ManualProfilePage searchParams={searchParams} />
    </Suspense>
  );
}
