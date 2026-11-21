import createMiddleware from "next-intl/middleware";
import { NextResponse, type NextRequest } from "next/server";
import { routing } from "./i18n/routing";

// Next.js 16 "proxy" (formerly middleware): locale detection and /fr|/ar prefixes.
const intlMiddleware = createMiddleware(routing);
const ACCESS_COOKIE = "masar_access_token";
const REFRESH_COOKIE = "masar_refresh_token";

function expiry(token: string): number {
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return Number(JSON.parse(atob(payload)).exp ?? 0);
  } catch {
    return 0;
  }
}

export default async function proxy(request: NextRequest) {
  const response = intlMiddleware(request);
  const current = request.cookies.get(ACCESS_COOKIE)?.value;
  const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
  const segments = request.nextUrl.pathname.split("/").filter(Boolean);
  const isOnboarding = segments[1] === "onboarding";
  const isAdmin = segments[1] === "admin";
  if ((isOnboarding || isAdmin) && !current && !refresh) {
    const locale = segments[0] === "ar" ? "ar" : "fr";
    const signInUrl = new URL(`/${locale}/sign-in`, request.url);
    signInUrl.searchParams.set("auth", "required");
    signInUrl.searchParams.set("next", `${request.nextUrl.pathname}${request.nextUrl.search}`);
    return NextResponse.redirect(signInUrl);
  }
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!refresh || !supabaseUrl || !anonKey || (current && expiry(current) > Date.now() / 1000 + 60)) return response;

  try {
    const refreshed = await fetch(`${supabaseUrl.replace(/\/$/, "")}/auth/v1/token?grant_type=refresh_token`, {
      method: "POST",
      headers: { "Content-Type": "application/json", apikey: anonKey },
      body: JSON.stringify({ refresh_token: refresh }),
      cache: "no-store",
    });
    if (!refreshed.ok) return response;
    const session = await refreshed.json() as { access_token: string; refresh_token: string; expires_in: number };
    const options = { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax" as const, path: "/" };
    response.cookies.set(ACCESS_COOKIE, session.access_token, { ...options, maxAge: session.expires_in });
    response.cookies.set(REFRESH_COOKIE, session.refresh_token, { ...options, maxAge: 60 * 60 * 24 * 30 });
  } catch {
    // Authenticated API calls will report their normal 401 if refresh cannot complete.
  }
  return response;
}

export const config = {
  // Every route except API routes, Next internals and static files.
  matcher: ["/((?!api|_next|_vercel|.*\\..*).*)"],
};
