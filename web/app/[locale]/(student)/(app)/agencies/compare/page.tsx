import { Suspense } from "react";
import { setRequestLocale } from "next-intl/server";
import { PageLoading } from "@/components/shared/page-loading";
import type { Locale } from "@/i18n/routing";
import { AgencyComparePage } from "@/features/agencies";

export default async function Page({ params }: { params: Promise<{ locale: string }> }) {
  setRequestLocale((await params).locale as Locale);
  return (
    <Suspense fallback={<PageLoading />}>
      <AgencyComparePage />
    </Suspense>
  );
}
