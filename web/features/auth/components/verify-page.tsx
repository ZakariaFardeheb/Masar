"use client";

import clsx from "clsx";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useTranslations } from "next-intl";
import { Link, useRouter } from "@/i18n/routing";
import { Icon } from "@/components/shared/icon";
import { verifyEmailOtp } from "@/lib/supabase";

const noopSubscribe = () => () => {};

/** S2 — 6-digit code verification (UC-S1). */
export default function VerifyPage() {
  const t = useTranslations("auth.verify");
  const router = useRouter();
  // Email typed on the sign-in step (sessionStorage), read without a setState-in-effect.
  const saved = useSyncExternalStore(
    noopSubscribe,
    () => sessionStorage.getItem("masar_email"),
    () => null,
  );
  const email = saved ?? "amine.b@gmail.com";
  const [digits, setDigits] = useState<string[]>(Array(6).fill(""));
  const [error, setError] = useState(false);
  const [seconds, setSeconds] = useState(42);
  const refs = useRef<(HTMLInputElement | null)[]>([]);

  useEffect(() => {
    refs.current[0]?.focus();
    const id = setInterval(() => setSeconds((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(id);
  }, []);

  function setDigit(i: number, v: string) {
    const clean = v.replace(/\D/g, "");
    if (clean.length > 1) {
      const next = clean.slice(0, 6).split("");
      setDigits([...next, ...Array(6 - next.length).fill("")]);
      refs.current[Math.min(next.length, 5)]?.focus();
      return;
    }
    const next = [...digits];
    next[i] = clean;
    setDigits(next);
    setError(false);
    if (clean && i < 5) refs.current[i + 1]?.focus();
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const code = digits.join("");
    if (code.length !== 6) {
      setError(true);
      return;
    }
    try {
      await verifyEmailOtp(email, code);
      router.push("/onboarding/about");
    } catch {
      setError(true);
    }
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-6">
      <Link
        href="/sign-in"
        className="inline-flex w-fit items-center gap-1.5 text-label-s text-ink-500 hover:text-ink-900"
      >
        <Icon name="chevron-left" size={16} />
        {t("change")}
      </Link>
      <span className="w-fit rounded-[20px] bg-brand-gradient-soft p-3.5 text-white shadow-glow">
        <Icon name="mail" size={26} />
      </span>
      <div className="flex flex-col gap-2">
        <h1 className="text-h1 text-ink-900">{t("title")}</h1>
        <p className="text-body-m text-ink-500">
          {t("subtitle")}{" "}
          <span className="font-semibold text-ink-900" dir="ltr">
            {email}
          </span>
        </p>
      </div>
      <div className="flex justify-between gap-2" dir="ltr">
        {digits.map((d, i) => (
          <input
            key={i}
            ref={(el) => {
              refs.current[i] = el;
            }}
            value={d}
            onChange={(e) => setDigit(i, e.target.value)}
            onKeyDown={(e) => e.key === "Backspace" && !d && i > 0 && refs.current[i - 1]?.focus()}
            inputMode="numeric"
            autoComplete={i === 0 ? "one-time-code" : "off"}
            aria-label={t("digit", { n: i + 1 })}
            maxLength={6}
            className={clsx(
              "glass h-[72px] w-full max-w-[62px] rounded-2xl text-center font-display text-num-l text-ink-900 outline-none transition duration-200 focus:border-brand-500 focus:shadow-glow-soft",
              error && "border-danger",
            )}
          />
        ))}
      </div>
      {error && <p className="text-body-s text-danger">{t("error")}</p>}
      <p className="flex items-center gap-1.5 text-label-s text-ink-500">
        <Icon name="refresh" size={16} />
        {seconds > 0 ? t("resendIn", { s: `0:${String(seconds).padStart(2, "0")}` }) : t("resend")}
      </p>
      <button
        type="submit"
        className="inline-flex items-center justify-center gap-2 rounded-full bg-brand-600 px-[26px] py-[15px] text-label-m text-white shadow-glow transition hover:bg-brand-500 active:scale-[0.98]"
      >
        {t("cta")}
        <Icon name="arrow-right" size={18} />
      </button>
    </form>
  );
}
