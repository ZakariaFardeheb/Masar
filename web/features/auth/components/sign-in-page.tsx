"use client";

import { useState, useSyncExternalStore } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/routing";
import { Button } from "@/components/shared/button";
import { Field } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Badge } from "@/components/shared/primitives";
import { sendEmailOtp } from "@/lib/supabase";

const noopSubscribe = () => () => {};

/** S2 — sign-in / sign-up with email OTP (UC-S1, SD-1 part A). */
export default function SignInPage() {
  const t = useTranslations("auth");
  const router = useRouter();
  // The landing page form posts ?email=… here (read without a setState-in-effect).
  const fromLanding = useSyncExternalStore(
    noopSubscribe,
    () => new URLSearchParams(window.location.search).get("email"),
    () => null,
  );
  const [typed, setEmail] = useState<string | null>(null);
  const email = typed ?? fromLanding ?? "amine.b@gmail.com";
  const [state, setState] = useState<"idle" | "sending" | "error">("idle");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!/^\S+@\S+\.\S+$/.test(email)) {
      setState("error");
      return;
    }
    setState("sending");
    try {
      await sendEmailOtp(email);
      sessionStorage.setItem("masar_email", email);
      router.push("/sign-in/verify");
    } catch {
      setState("error");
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
          error={state === "error" ? t("signin.error") : undefined}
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
        <div className="flex items-center gap-3 text-caption text-ink-400">
          <span className="h-px flex-1 bg-surface-line" />
          {t("signin.or")}
          <span className="h-px flex-1 bg-surface-line" />
        </div>
        <Button href="/admin" variant="glass" block>
          {t("signin.admin")}
        </Button>
      </form>
      <p className="text-center text-caption text-ink-400">{t("signin.terms")}</p>
    </>
  );
}
