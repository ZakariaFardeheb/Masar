import { Suspense } from "react";
import { setRequestLocale } from "next-intl/server";
import { PageLoading } from "@/components/shared/page-loading";
import type { Locale } from "@/i18n/routing";
import { QuestionsPage } from "@/features/onboarding";

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ from?: string; manual?: string }>;
}) {
  setRequestLocale((await params).locale as Locale);
  return (
    <Suspense fallback={<PageLoading />}>
      <QuestionsPage searchParams={searchParams} />
    </Suspense>
  );
}
