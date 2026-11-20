import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { Logo } from "@/components/shared/brand";
import { LanguageSwitcher } from "@/components/shared/language-switcher";
import { Icon, type IconName } from "@/components/shared/icon";
import { GlowOrbs } from "@/components/shared/primitives";

/** Split auth layout (Figma "Visitor · Sign in" / "Verify code"): gradient brand panel + form side. */
export default async function AuthLayout({ children }: { children: React.ReactNode; locale?: string }) {
  const t = await getTranslations("auth");
  const stats: { icon: IconName; n: string; key: "s1" | "s2" | "s3" }[] = [
    { icon: "sparkle", n: "18 s", key: "s1" },
    { icon: "chart", n: "86", key: "s2" },
    { icon: "wallet", n: "1,62 M", key: "s3" },
  ];
  return (
    <div className="relative flex min-h-screen gap-0 p-3 sm:p-5">
      <GlowOrbs variant="auth" />
      <aside className="relative hidden w-[680px] shrink-0 flex-col gap-6 overflow-hidden rounded-[36px] bg-hero-gradient px-14 py-12 text-white lg:flex">
        <GlowOrbs variant="hero" />
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 opacity-[0.08] [background-image:linear-gradient(white_1px,transparent_1px),linear-gradient(90deg,white_1px,transparent_1px)] [background-size:100px_100px]"
        />
        <div className="relative">
          <Logo href="/" light />
        </div>
        <div className="flex-1" />
        <h2 className="relative text-display-l">{t("panel.title")}</h2>
        <p className="relative text-body-l text-white/85">{t("panel.text")}</p>
        <div className="relative grid grid-cols-3 gap-3.5">
          {stats.map((s) => (
            <div key={s.key} className="glass-on-color flex flex-col gap-1.5 rounded-[20px] p-4">
              <Icon name={s.icon} size={18} />
              <span className="text-num-m">{s.n}</span>
              <span className="text-caption text-white/85">{t(`panel.${s.key}`)}</span>
            </div>
          ))}
        </div>
        <p className="relative flex items-center gap-2 text-label-s text-white/90">
          <Icon name="shield" size={16} />
          {t("panel.law")}
        </p>
      </aside>
      <div className="relative flex flex-1 flex-col items-center px-2 sm:px-10">
        <div className="flex w-full items-center justify-between pt-3">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-label-s text-ink-500 hover:text-ink-900"
          >
            <Icon name="chevron-left" size={16} />
            {t("backHome")}
          </Link>
          <LanguageSwitcher />
        </div>
        <div className="flex w-full max-w-[440px] flex-1 flex-col justify-center gap-6 py-10">{children}</div>
        <p className="pb-2 text-center text-caption text-ink-400">{t("footer")}</p>
      </div>
    </div>
  );
}
