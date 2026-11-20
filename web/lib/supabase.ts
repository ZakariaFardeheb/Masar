"use client";

import { createClient, type SupabaseClient } from "@supabase/supabase-js";

/** Supabase is used only for sign-in (email OTP, plan §7.3). All data goes through the FastAPI API. */
let client: SupabaseClient | null | undefined;

export function getSupabase(): SupabaseClient | null {
  if (client !== undefined) return client;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  client = url && key ? createClient(url, key) : null;
  return client;
}

/** Sends the 6-digit code. Without Supabase env vars (mock mode) it resolves immediately. */
export async function sendEmailOtp(email: string) {
  const sb = getSupabase();
  if (!sb) return { mock: true as const };
  const { error } = await sb.auth.signInWithOtp({ email, options: { shouldCreateUser: true } });
  if (error) throw error;
  return { mock: false as const };
}

export async function verifyEmailOtp(email: string, token: string) {
  const sb = getSupabase();
  if (!sb) return { mock: true as const, accessToken: null };
  const { data, error } = await sb.auth.verifyOtp({ email, token, type: "email" });
  if (error) throw error;
  return { mock: false as const, accessToken: data.session?.access_token ?? null };
}
