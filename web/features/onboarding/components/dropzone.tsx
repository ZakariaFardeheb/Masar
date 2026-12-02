"use client";

import clsx from "clsx";
import { useRef, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Link, useRouter } from "@/i18n/routing";
import { Icon } from "@/components/shared/icon";
import { apiBrowserRequest } from "@/lib/api-browser";

const ACCEPT = ".pdf,.docx,.jpg,.jpeg,.png";
const MAX_MB = 10;

/** Drop zone — validates type and size (US-02 AC1) then continues to the review step. */
export function Dropzone() {
  const t = useTranslations("onboarding.upload");
  const locale = useLocale();
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  async function handle(files: FileList | null) {
    const f = files?.[0];
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!ACCEPT.includes(`.${ext}`)) return setError(t("errorType"));
    if (f.size > MAX_MB * 1024 * 1024) return setError(t("errorSize"));
    if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") {
      router.push("/onboarding/questions?from=cv");
      return;
    }
    setError(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.set("file", f);
      form.set("doc_kind", "cv");
      const accepted = await apiBrowserRequest<{ upload_id: string }>("/profile/cv", {
        method: "POST",
        body: form,
        locale,
      });
      for (let attempt = 0; attempt < 60; attempt += 1) {
        const status = await apiBrowserRequest<{ status: string; error?: string | null }>(
          `/profile/cv/${encodeURIComponent(accepted.upload_id)}`,
          { locale },
        );
        if (status.status === "done") {
          router.push(`/onboarding/questions?from=cv&upload=${encodeURIComponent(accepted.upload_id)}`);
          return;
        }
        if (status.status === "failed" || status.status === "thin") {
          throw new Error(status.error ?? "CV_EXTRACTION_FAILED");
        }
        await new Promise((resolve) => setTimeout(resolve, 2000));
      }
      throw new Error("CV_EXTRACTION_TIMEOUT");
    } catch (cause) {
      if (cause instanceof TypeError
        || (cause && typeof cause === "object" && "status" in cause && cause.status === 503)) {
        router.push("/onboarding/questions?from=cv");
        return;
      }
      setError(cause instanceof Error ? cause.message : t("errorType"));
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="flex flex-1 flex-col gap-2">
      <button
        type="button"
        onClick={() => input.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          handle(e.dataTransfer.files);
        }}
        disabled={uploading}
        className={clsx(
          "flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-[26px] border-[1.5px] border-dashed px-6 py-10 transition duration-300 ease-smooth",
          over ? "border-brand-600 bg-brand-100/70" : "border-brand-400 bg-brand-50/60 hover:bg-brand-50",
        )}
      >
        <span className="rounded-[22px] bg-brand-gradient-soft p-[18px] text-white shadow-glow">
          <Icon name="upload" size={28} />
        </span>
        <span className="text-h3 text-ink-900">{uploading ? t("uploading") : t("drop")}</span>
        <span className="text-body-s text-ink-500">{t("dropHint")}</span>
      </button>
      <input
        ref={input}
        type="file"
        accept={ACCEPT}
        className="sr-only"
        onChange={(e) => handle(e.target.files)}
      />
      <Link
        href="/onboarding/manual"
        className="flex items-center justify-between gap-4 rounded-[18px] border border-surface-line bg-white/70 px-5 py-4 transition hover:border-brand-400 hover:bg-brand-50"
      >
        <span>
          <span className="block text-label-m text-ink-900">{t("manual.title")}</span>
          <span className="mt-1 block text-body-s text-ink-500">{t("manual.text")}</span>
        </span>
        <Icon name="arrow-right" size={18} className="shrink-0 text-brand-600 rtl:rotate-180" />
      </Link>
      {error && <p className="text-body-s text-danger">{error}</p>}
    </div>
  );
}
