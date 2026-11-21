"use client";

import { createClient, type SupabaseClient } from "@supabase/supabase-js";

/** Supabase is used for password authentication. All application data goes through FastAPI. */
let client: SupabaseClient | null | undefined;

export function getSupabase(): SupabaseClient | null {
  if (client !== undefined) return client;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  client = url && key ? createClient(url, key) : null;
  return client;
}

export async function signUpWithPassword(email: string, password: string) {
  const sb = getSupabase();
  if (!sb) {
    if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") return { mock: true as const, confirmationRequired: false, session: null };
    throw new Error("Supabase sign-in is not configured");
  }
  const { data, error } = await sb.auth.signUp({ email, password });
  if (error) throw error;
  return {
    mock: false as const,
    confirmationRequired: !data.session,
    session: data.session
      ? {
          accessToken: data.session.access_token,
          refreshToken: data.session.refresh_token,
          expiresIn: data.session.expires_in ?? 3600,
        }
      : null,
  };
}

export async function signInWithPassword(email: string, password: string) {
  const sb = getSupabase();
  if (!sb) {
    if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") return { mock: true as const, confirmationRequired: false, session: null };
    throw new Error("Supabase sign-in is not configured");
  }
  const { data, error } = await sb.auth.signInWithPassword({ email, password });
  if (error) throw error;
  return {
    mock: false as const,
    confirmationRequired: false,
    session: data.session
      ? {
          accessToken: data.session.access_token,
          refreshToken: data.session.refresh_token,
          expiresIn: data.session.expires_in ?? 3600,
        }
      : null,
  };
}
