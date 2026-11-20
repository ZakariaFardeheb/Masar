import { defineRouting } from "next-intl/routing";
import { createNavigation } from "next-intl/navigation";

/** Student area: French and Arabic (RTL). Admin area: French only (plan §2.7 NF-03). */
export const routing = defineRouting({
  locales: ["fr", "ar"],
  defaultLocale: "fr",
});

export type Locale = (typeof routing.locales)[number];

export const { Link, redirect, usePathname, useRouter, getPathname } = createNavigation(routing);
