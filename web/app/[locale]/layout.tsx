import type { Metadata, Viewport } from "next";
import { notFound } from "next/navigation";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations, setRequestLocale } from "next-intl/server";
import { Cairo, Inter, Montserrat, Noto_Sans_Arabic } from "next/font/google";
import { routing } from "@/i18n/routing";
import { Providers } from "@/components/shared/providers";
import "../globals.css";

const montserrat = Montserrat({ subsets: ["latin"], weight: ["500", "600", "700"], variable: "--font-montserrat" });
const inter = Inter({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-inter" });
const cairo = Cairo({ subsets: ["arabic", "latin"], weight: ["600", "700"], variable: "--font-cairo" });
const notoArabic = Noto_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600"], variable: "--font-noto-arabic" });

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export async function generateMetadata({ params }: { children?: React.ReactNode; params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: hasLocale(routing.locales, locale) ? locale : "fr", namespace: "meta" });
  return {
    title: { default: t("title"), template: "%s · Masar" },
    description: t("description"),
    manifest: "/manifest.webmanifest",
    icons: { icon: "/brand/masar-mark.svg" },
  };
}

export const viewport: Viewport = { themeColor: "#2453FF", width: "device-width", initialScale: 1 };

/** Root layout per locale: lang/dir, fonts (Latin + Arabic), translations. */
export default async function LocaleLayout({ children, params }: { children?: React.ReactNode; params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) notFound();
  setRequestLocale(locale);
  const messages = await getMessages();
  const isAr = locale === "ar";

  return (
    <html
      lang={locale}
      dir={isAr ? "rtl" : "ltr"}
      data-script={isAr ? "arabic" : "latin"}
      className={`${montserrat.variable} ${inter.variable} ${cairo.variable} ${notoArabic.variable}`}
    >
      <body className="min-h-screen" suppressHydrationWarning>
        <NextIntlClientProvider locale={locale} messages={messages}>
          <Providers>{children}</Providers>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
