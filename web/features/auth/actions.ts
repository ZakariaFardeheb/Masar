"use server";

import { cookies } from "next/headers";
import { ApiError, apiRequest, USE_MOCKS } from "@/lib/api";

const ACCESS_TOKEN_COOKIE = "masar_access_token";
const REFRESH_TOKEN_COOKIE = "masar_refresh_token";

export async function resolveLoginDestination({
  requestedNext,
  isSignUp,
}: {
  requestedNext: string | null;
  isSignUp: boolean;
}): Promise<{ destination: string } | { error: "api_auth" | "api_unavailable" | "admin_not_provisioned" }> {
  const next = requestedNext?.startsWith("/onboarding/") && !requestedNext.startsWith("//")
    ? requestedNext
    : null;
  if (isSignUp) return { destination: "/onboarding/about" };
  if (USE_MOCKS) return { destination: next ?? "/dashboard" };

  try {
    await apiRequest("/admin/stats");
    return { destination: "/admin" };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return { error: "api_auth" };
    if (error instanceof ApiError && error.status >= 500) return { destination: next ?? "/dashboard" };
    if (!(error instanceof ApiError && error.status === 403)) throw error;
  }

  try {
    const user = await apiRequest<{ role: "student" | "admin" }>("/me");
    if (user.role === "admin") return { destination: "/admin" };
    if (next) return { destination: next };

    const profile = await apiRequest<{ confirmed: boolean }>("/profile");
    return { destination: profile.confirmed ? "/dashboard" : "/onboarding/about" };
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      if (requestedNext === "/admin") return { error: "admin_not_provisioned" };
      // A newly authenticated student has no public.users row until the first form is saved.
      return { destination: "/onboarding/about" };
    }
    if (error instanceof ApiError && error.status === 401) return { error: "api_auth" };
    if (error instanceof ApiError && error.status >= 500) return { destination: next ?? "/dashboard" };
    throw error;
  }
}

export async function persistAuthSession(session: {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
}) {
  const jar = await cookies();
  const options = {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax" as const,
    path: "/",
  };
  jar.delete("masar_demo_plan");
  jar.set(ACCESS_TOKEN_COOKIE, session.accessToken, { ...options, maxAge: session.expiresIn });
  jar.set(REFRESH_TOKEN_COOKIE, session.refreshToken, { ...options, maxAge: 60 * 60 * 24 * 30 });
}

export async function clearAuthSession() {
  const jar = await cookies();
  jar.delete(ACCESS_TOKEN_COOKIE);
  jar.delete(REFRESH_TOKEN_COOKIE);
  jar.delete("masar_demo_plan");
}

export async function persistLanguage(locale: "fr" | "ar") {
  if (USE_MOCKS) return;
  try {
    await apiRequest("/me/language", {
      method: "PUT",
      body: { ui_language: locale },
    });
  } catch (error) {
    // Language navigation is local; a temporary API/database outage should
    // not prevent the user from switching the interface language.
    if (!(error instanceof ApiError && error.status >= 500)) throw error;
  }
}
