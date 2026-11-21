"use client";

import clsx from "clsx";
import { useState, useSyncExternalStore } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/routing";
import { Field } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Badge } from "@/components/shared/primitives";
import { signInWithPassword, signUpWithPassword } from "@/lib/supabase";
import { persistAuthSession, resolveLoginDestination } from "../actions";

const noopSubscribe = () => () => {};

/** S2 — password sign-in / sign-up. */
export default function SignInPage() {
  const t = useTranslations("auth");
  const router = useRouter();
  // The landing page form posts ?email=… here (read without a setState-in-effect).
  const signInQuery = useSyncExternalStore(
    noopSubscribe,
    () => {
      const query = new URLSearchParams(window.location.search);
      return `${query.get("email") ?? ""}\n${query.get("next") ?? ""}\n${query.get("auth") ?? ""}`;
    },
    () => "\n\n",
  );
  const [landingEmail, requestedNext, authRequired] = signInQuery.split("\n");
  const [typed, setEmail] = useState<string | null>(null);
  const email = typed ?? landingEmail ?? "";
  const [password, setPassword] = useState("");
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [state, setState] = useState<"idle" | "sending" | "email_error" | "password_error" | "auth_error" | "email_confirmation">("idle");
  const [authMessage, setAuthMessage] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setAuthMessage("");
    if (!/^\S+@\S+\.\S+$/.test(email)) {
      setState("email_error");
      return;
    }
    if (password.length < 8) {
      setState("password_error");
      return;
    }
    setState("sending");
    try {
      const result =
        mode === "signup"
          ? await signUpWithPassword(email, password)
          : await signInWithPassword(email, password);
      if (mode === "signup" && result.confirmationRequired) {
        setState("email_confirmation");
        setAuthMessage(t("signin.confirmEmail"));
        return;
      }
      if (!result.session && !result.mock) {
        setState("auth_error");
        setAuthMessage(mode === "signup" ? t("signin.signupFailed") : t("signin.signinFailed"));
        return;
      }
      if (result.session) await persistAuthSession(result.session);
      sessionStorage.setItem("masar_email", email);
      const destination = await resolveLoginDestination({
        requestedNext: requestedNext || (authRequired === "required" ? "/onboarding/about" : null),
        isSignUp: mode === "signup",
      });
      if ("error" in destination) {
        setState("auth_error");
        setAuthMessage(
          destination.error === "api_auth"
            ? t("signin.apiAuthError")
            : destination.error === "admin_not_provisioned"
              ? t("signin.adminNotProvisioned")
              : t("signin.apiUnavailable"),
        );
        return;
      }
      router.push(destination.destination);
    } catch (error) {
      const detail = error instanceof Error ? `${error.name} ${error.message}` : String(error);
      if (/user already registered|already registered/i.test(detail)) {
        setMode("signin");
        setState("auth_error");
        setAuthMessage(t("signin.accountExists"));
        return;
      }
      setState("auth_error");
      setAuthMessage(/network|fetch|cors/i.test(detail)
        ? t("signin.networkError")
        : `${mode === "signup" ? t("signin.signupFailed") : t("signin.signinFailed")} ${detail}`.trim());
    }
  }

  return (
    <>
      <div className="flex flex-col gap-2">
        <Badge tone="brand" className="w-fit">
          {t("signin.badge")}
        </Badge>
        <h1 className="text-h1 text-ink-900">{t("signin.title")}</h1>
        <p className="text-body-m text-ink-500">{t("signin.subtitle")}</p>
      </div>
      <form onSubmit={submit} className="glass flex flex-col gap-4 rounded-[26px] p-6" noValidate>
        <div className="grid grid-cols-2 rounded-[14px] bg-brand-50 p-1">
          <button
            type="button"
            onClick={() => setMode("signin")}
            className={clsx("rounded-[10px] px-3 py-2 text-label-s", mode === "signin" ? "bg-white text-ink-900 shadow-soft" : "text-ink-500")}
          >
            {t("signin.signin")}
          </button>
          <button
            type="button"
            onClick={() => setMode("signup")}
            className={clsx("rounded-[10px] px-3 py-2 text-label-s", mode === "signup" ? "bg-white text-ink-900 shadow-soft" : "text-ink-500")}
          >
            {t("signin.signup")}
          </button>
        </div>
        <Field
          label={t("signin.email")}
          icon="mail"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            setState("idle");
          }}
          error={state === "email_error" ? t("signin.emailError") : undefined}
          required
        />
        <Field
          label={t("signin.password")}
          icon="lock"
          type="password"
          autoComplete={mode === "signup" ? "new-password" : "current-password"}
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            setState("idle");
          }}
          error={state === "password_error" ? t("signin.passwordError") : undefined}
          minLength={8}
          required
        />
        <button
          type="submit"
          disabled={state === "sending"}
          className="inline-flex items-center justify-center gap-2 rounded-full bg-brand-600 px-[26px] py-[15px] text-label-m text-white shadow-glow transition hover:bg-brand-500 active:scale-[0.98] disabled:opacity-60"
        >
          {state === "sending" ? t("signin.sending") : t("signin.cta")}
          <Icon name="arrow-right" size={18} />
        </button>
        {(state === "auth_error" || state === "email_confirmation") && (
          <p role="status" className={state === "auth_error" ? "text-body-s text-danger" : "text-body-s text-brand-700"}>{authMessage}</p>
        )}
      </form>
      <p className="text-center text-caption text-ink-400">{t("signin.terms")}</p>
    </>
  );
}
