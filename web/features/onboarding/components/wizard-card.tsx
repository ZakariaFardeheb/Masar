import { getTranslations } from "next-intl/server";
import { Button } from "@/components/shared/button";
import { Badge } from "@/components/shared/primitives";

/** Centred heading + glass card + Back / Continue footer used by every onboarding step. */
export async function WizardCard({
  step,
  title,
  subtitle,
  back,
  next,
  nextLabel,
  children,
}: {
  step: number;
  title: string;
  subtitle: string;
  back: string;
  next: string;
  nextLabel?: string;
  children: React.ReactNode;
}) {
  const t = await getTranslations("onboarding");
  return (
    <>
      <div className="flex max-w-[680px] flex-col items-center gap-2 pt-3 text-center">
        <Badge tone="brand">{t("stepOf", { step, total: 4 })}</Badge>
        <h1 className="text-h1 text-ink-900">{title}</h1>
        <p className="text-body-l text-ink-500">{subtitle}</p>
      </div>
      <section className="glass flex w-full max-w-[900px] flex-col gap-5 rounded-[32px] p-5 sm:px-9 sm:py-8">
        {children}
        <div className="flex items-center justify-between gap-3 border-t border-surface-line pt-5">
          <Button href={back} variant="glass">
            {t("back")}
          </Button>
          <Button href={next} arrow>
            {nextLabel ?? t("continue")}
          </Button>
        </div>
      </section>
    </>
  );
}
