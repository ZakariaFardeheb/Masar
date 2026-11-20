import { Suspense } from "react";
import { PageLoading } from "@/components/shared/page-loading";
import { ImportReviewPage } from "@/features/admin";

export default function Page({ params }: { params: Promise<{ locale: string; id: string }> }) {
  return (
    <Suspense fallback={<PageLoading />}>
      <ImportReviewPage params={params} />
    </Suspense>
  );
}
