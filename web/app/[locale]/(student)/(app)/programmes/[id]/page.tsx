import { Suspense } from "react";
import { PageLoading } from "@/components/shared/page-loading";
import { ProgrammeCostPage } from "@/features/programmes";

export default function Page({ params }: { params: Promise<{ locale: string; id: string }> }) {
  return (
    <Suspense fallback={<PageLoading />}>
      <ProgrammeCostPage params={params} />
    </Suspense>
  );
}
