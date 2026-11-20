import { getTranslations } from "next-intl/server";
import { Logo } from "@/components/shared/brand";
import { Button } from "@/components/shared/button";
import { GlowOrbs } from "@/components/shared/primitives";
import { WizardStepper } from "./stepper";

/** Onboarding wizard shell (UC-S1 → S3): logo, 4-step pill stepper, save & exit. */
export default async function OnboardingLayout({ children }: { children: React.ReactNode; locale?: string }) {
  const t = await getTranslations("onboarding");
  return (
    <div className="relative min-h-screen overflow-hidden">
      <GlowOrbs variant="auth" />
      <div className="relative mx-auto flex max-w-[1440px] flex-col items-center gap-7 px-4 pb-10 sm:px-12">
        <header className="flex w-full flex-wrap items-center justify-between gap-4 py-5">
          <Logo href="/" />
          <WizardStepper />
          <Button href="/" variant="ghost" size="m">
            {t("saveExit")}
          </Button>
        </header>
        {children}
      </div>
    </div>
  );
}
