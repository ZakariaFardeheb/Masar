"use server";

import { cookies } from "next/headers";
import { getLocale } from "next-intl/server";
import { redirect } from "@/i18n/routing";
import { apiRequest, ApiError, USE_MOCKS } from "@/lib/api";

export async function saveAccount(form: FormData) {
  const consents = form.getAll("consents").map(String);
  const fullName = String(form.get("full_name") ?? "").trim();
  const dateOfBirth = String(form.get("date_of_birth") ?? "").trim();
  const wilaya = String(form.get("wilaya") ?? "").trim();
  const commune = String(form.get("commune") ?? "").trim();
  const dateMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateOfBirth);
  const validDate = dateMatch
    ? (() => {
        const [, year, month, day] = dateMatch;
        const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)));
        return date.getUTCFullYear() === Number(year)
          && date.getUTCMonth() === Number(month) - 1
          && date.getUTCDate() === Number(day);
      })()
    : false;
  if (!consents.includes("data_processing") || !validDate) {
    redirect({
      href: { pathname: "/onboarding/about", query: { error: "invalid_profile" } },
      locale: await getLocale(),
    });
  }
  if (fullName.length < 2 || fullName.length > 200 || wilaya.length < 1 || wilaya.length > 100
    || commune.length < 1 || commune.length > 120) {
    redirect({
      href: { pathname: "/onboarding/about", query: { error: "invalid_profile" } },
      locale: await getLocale(),
    });
  }
  if (!USE_MOCKS) {
    const jar = await cookies();
    if (!jar.get("masar_access_token")?.value) {
      redirect({
        href: { pathname: "/sign-in", query: { auth: "required", next: "/onboarding/about" } },
        locale: await getLocale(),
      });
    }
    try {
      await apiRequest("/me", {
        method: "POST",
        body: {
          full_name: fullName,
          date_of_birth: dateOfBirth,
          wilaya,
          commune,
          consents,
        },
      });
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.status === 503) redirect({ href: "/onboarding/upload", locale: await getLocale() });
        // The cookie can outlive the Supabase access token (for example after
        // opening an old onboarding tab). Send the student back through sign-in
        // so a fresh session is stored before retrying this save.
        if (error.status === 401) {
          redirect({
            href: {
              pathname: "/sign-in",
              query: { auth: "required", next: "/onboarding/about" },
            },
            locale: await getLocale(),
          });
        }
        if (error.status === 400 || error.status === 422) {
          redirect({ href: { pathname: "/onboarding/about", query: { error: "invalid_profile" } }, locale: await getLocale() });
        }
      }
      throw error;
    }
  }
  redirect({ href: "/onboarding/upload", locale: await getLocale() });
}

export async function saveQuestionAnswer(form: FormData) {
  const locale = await getLocale();
  const field = String(form.get("field") ?? "");
  const value = String(form.get("answer") ?? "").trim();
  const updates: Record<string, unknown> = {};

  if (field === "language") {
    const languageField = String(form.get("language_field") ?? "");
    const languageLevel = value;
    if (!["lang_fr", "lang_en", "lang_de", "lang_tr"].includes(languageField)) {
      redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
    }
    updates[languageField] = languageLevel;
  } else if (field === "bac_year" || field === "budget_dzd") {
    const number = Number(value);
    if (!value || !Number.isFinite(number)
      || (field === "bac_year" && (number < 0 || number > 2027))) {
      redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
    }
    updates[field] = Math.round(number);
  } else if (field === "bac_avg") {
    const number = Number(value);
    if (!value || !Number.isFinite(number)) {
      redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
    }
    updates[field] = number;
  } else if (field === "has_guarantor") {
    if (value !== "true" && value !== "false") {
      redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
    }
    updates[field] = value === "true";
  } else if (["target_countries", "target_fields", "study_languages"].includes(field)) {
    const answers = form.getAll("answer").map(String).map((item) => item.trim()).filter(Boolean);
    updates[field] = field === "target_fields" && answers.length === 1
      ? answers[0].split(",").map((item) => item.trim()).filter(Boolean)
      : answers;
  } else if (["bac_stream", "level", "major", "lang_fr", "lang_en", "lang_de", "lang_tr", "target_level"].includes(field)) {
    if (!value) redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
    updates[field] = value;
  } else {
    redirect({ href: { pathname: "/onboarding/questions", query: { error: "invalid_answer" } }, locale });
  }

  try {
    if (!USE_MOCKS) await apiRequest("/profile", { method: "PUT", body: updates });
    // The yearly budget is the final onboarding question. Continue directly to
    // the dashboard instead of asking the remaining optional profile questions.
    if (field === "budget_dzd") {
      try {
        if (!USE_MOCKS) await apiRequest("/profile/confirm", { method: "POST" });
      } catch (error) {
        // Keep onboarding moving for profiles that lack optional extracted
        // details; the dashboard remains available for later profile edits.
        if (!(error instanceof ApiError && (error.status === 409 || error.status === 422))) {
          throw error;
        }
      }
      redirect({ href: "/dashboard", locale });
    }
    if (USE_MOCKS) redirect({ href: "/dashboard", locale });
    const next = await apiRequest<{ remaining: number }>("/profile/questions");
    if (next.remaining > 0) {
      redirect({ href: { pathname: "/onboarding/questions", query: { manual: "true" } }, locale });
    }
    await apiRequest("/profile/confirm", { method: "POST" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      redirect({ href: { pathname: "/sign-in", query: { auth: "required", next: "/onboarding/questions" } }, locale });
    }
    if (error instanceof ApiError && error.status === 409) {
      redirect({ href: "/onboarding/questions", locale });
    }
    if (error instanceof ApiError && error.status === 503) {
      redirect({ href: field === "budget_dzd" ? "/dashboard" : "/onboarding/questions", locale });
    }
    throw error;
  }

  redirect({ href: "/dashboard", locale });
}

export async function saveManualProfile(form: FormData) {
  const locale = await getLocale();
  const bacAvg = Number(String(form.get("bac_avg") ?? ""));
  const level = String(form.get("level") ?? "");
  const major = String(form.get("major") ?? "").trim();
  const certificates = form.getAll("certificates").map(String).filter(Boolean);
  const targetCountries = String(form.get("target_countries") ?? "")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);
  const targetLevel = level === "M1" || level === "M2" ? level : level === "bac" ? "L1" : level === "L1" || level === "L2" ? "L1" : "L3";

  if (!Number.isFinite(bacAvg) || bacAvg < 0 || bacAvg > 20
    || !String(form.get("bac_stream") ?? "").trim()
    || !level
    || (["L1", "L2", "L3", "M1", "M2"].includes(level) && !major)
    || targetCountries.length === 0) {
    redirect({ href: { pathname: "/onboarding/manual", query: { error: "invalid_profile" } }, locale });
  }

  const updates: Record<string, unknown> = {
    bac_stream: String(form.get("bac_stream") ?? ""),
    bac_avg: bacAvg,
    level,
    major: major || null,
    certificates,
    has_guarantor: false,
    target_countries: targetCountries,
    target_fields: [],
    study_languages: [],
    target_level: targetLevel,
  };

  try {
    if (!USE_MOCKS) {
      await apiRequest("/profile", { method: "PUT", body: updates });
    }
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      redirect({ href: { pathname: "/sign-in", query: { auth: "required", next: "/onboarding/manual" } }, locale });
    }
    if (error instanceof ApiError && (error.status === 409 || error.status === 400 || error.status === 422)) {
      redirect({ href: { pathname: "/onboarding/manual", query: { error: "invalid_profile" } }, locale });
    }
    if (error instanceof ApiError && error.status === 503) redirect({ href: "/onboarding/questions", locale });
    throw error;
  }

  redirect({ href: "/onboarding/questions", locale });
}

export async function confirmProfile() {
  const locale = await getLocale();
  try {
    if (!USE_MOCKS) await apiRequest("/profile/confirm", { method: "POST" });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      redirect({ href: { pathname: "/sign-in", query: { auth: "required", next: "/onboarding/questions" } }, locale });
    }
    if (error instanceof ApiError && error.status === 409) {
      redirect({ href: "/onboarding/questions", locale });
    }
    if (error instanceof ApiError && error.status === 503) redirect({ href: "/dashboard", locale });
    throw error;
  }
  redirect({ href: "/dashboard", locale });
}
