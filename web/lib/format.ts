/** Number and date formatting. Algeria uses Latin digits in Arabic too (ar-DZ). */
const numberLocale = (locale: string) => (locale === "ar" ? "ar-DZ" : "fr-FR");

export function formatNumber(n: number, locale: string, digits = 0) {
  return new Intl.NumberFormat(numberLocale(locale), {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
    numberingSystem: "latn",
  }).format(n);
}

/** 1 624 000 → "1,62" (millions, for compact cards). */
export function formatMillions(n: number, locale: string) {
  return formatNumber(n / 1_000_000, locale, 2);
}

export function formatDate(
  iso: string,
  locale: string,
  opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short", year: "numeric" },
) {
  return new Intl.DateTimeFormat(numberLocale(locale), {
    timeZone: "Africa/Algiers",
    numberingSystem: "latn",
    ...opts,
  }).format(new Date(iso));
}

export function dayAndMonth(iso: string, locale: string) {
  const d = new Date(iso);
  return {
    day: new Intl.DateTimeFormat(numberLocale(locale), {
      day: "2-digit",
      timeZone: "Africa/Algiers",
      numberingSystem: "latn",
    }).format(d),
    month: new Intl.DateTimeFormat(numberLocale(locale), { month: "short", timeZone: "Africa/Algiers" })
      .format(d)
      .replace(".", "")
      .toUpperCase(),
  };
}
