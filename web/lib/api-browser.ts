"use client";

import { getSupabase } from "./supabase";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class BrowserApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
    this.name = "BrowserApiError";
  }
}

export async function apiBrowserRequest<T>(
  path: string,
  options: { method?: string; body?: BodyInit; locale?: string } = {},
): Promise<T> {
  const { data } = await getSupabase()?.auth.getSession() ?? { data: { session: null } };
  const headers = new Headers({ Accept: "application/json" });
  if (data.session?.access_token) headers.set("Authorization", `Bearer ${data.session.access_token}`);
  if (options.locale) headers.set("Accept-Language", options.locale);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(`${BASE_URL}${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body,
    cache: "no-store",
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => undefined);
    throw new BrowserApiError(
      response.status,
      payload?.error?.code ?? `HTTP_${response.status}`,
      payload?.error?.message ?? response.statusText,
    );
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
