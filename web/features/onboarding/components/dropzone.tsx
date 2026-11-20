"use client";

import clsx from "clsx";
import { useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/routing";
import { Icon } from "@/components/shared/icon";

const ACCEPT = ".pdf,.docx,.jpg,.jpeg,.png";
const MAX_MB = 10;

/** Drop zone — validates type and size (US-02 AC1) then continues to the review step. */
export function Dropzone() {
  const t = useTranslations("onboarding.upload");
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handle(files: FileList | null) {
    const f = files?.[0];
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!ACCEPT.includes(ext)) return setError(t("errorType"));
    if (f.size > MAX_MB * 1024 * 1024) return setError(t("errorSize"));
    setError(null);
    // POST /profile/cv (multipart) → poll GET /profile/cv/{id} every 2 s — mocked here.
    router.push("/onboarding/review");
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
        className={clsx(
          "flex min-h-[260px] flex-col items-center justify-center gap-3 rounded-[26px] border-[1.5px] border-dashed px-6 py-10 transition duration-300 ease-smooth",
          over ? "border-brand-600 bg-brand-100/70" : "border-brand-400 bg-brand-50/60 hover:bg-brand-50",
        )}
      >
        <span className="rounded-[22px] bg-brand-gradient-soft p-[18px] text-white shadow-glow">
          <Icon name="upload" size={28} />
        </span>
        <span className="text-h3 text-ink-900">{t("drop")}</span>
        <span className="text-body-s text-ink-500">{t("dropHint")}</span>
      </button>
      <input
        ref={input}
        type="file"
        accept={ACCEPT}
        className="sr-only"
        onChange={(e) => handle(e.target.files)}
      />
      {error && <p className="text-body-s text-danger">{error}</p>}
    </div>
  );
}
