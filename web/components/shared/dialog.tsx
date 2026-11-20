"use client";

import clsx from "clsx";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useTranslations } from "next-intl";
import { Icon } from "./icon";
import { buttonClass, type ButtonSize, type ButtonVariant } from "./button";

const DialogCtx = createContext<{ close: () => void }>({ close: () => {} });
export const useDialog = () => useContext(DialogCtx);

/**
 * Overlay dialog — mirrors the Figma "Modal · …" frames (dissolve in 250 ms, centred, glass card).
 * Closes on Escape, backdrop click and any <DialogClose>.
 */
export function Dialog({
  title,
  trigger,
  triggerVariant = "primary",
  triggerSize = "m",
  triggerClassName,
  width = 560,
  children,
}: {
  title: React.ReactNode;
  trigger: React.ReactNode;
  triggerVariant?: ButtonVariant | "unstyled";
  triggerSize?: ButtonSize;
  triggerClassName?: string;
  width?: number;
  children: React.ReactNode;
}) {
  const t = useTranslations("common");
  const [open, setOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const close = useCallback(() => setOpen(false), []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("keydown", onKey);
    panelRef.current?.focus();
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [open, close]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className={clsx(
          triggerVariant !== "unstyled" && buttonClass(triggerVariant, triggerSize),
          triggerClassName,
        )}
      >
        {trigger}
      </button>
      {open &&
        createPortal(
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <div
              className="absolute inset-0 animate-fade-in bg-ink-900/40 backdrop-blur-sm"
              onClick={close}
              aria-hidden
            />
            <div
              ref={panelRef}
              role="dialog"
              aria-modal="true"
              tabIndex={-1}
              className="relative max-h-[90vh] w-full animate-dialog-in overflow-y-auto rounded-[28px] border border-white/80 bg-white p-7 shadow-glass outline-none"
              style={{ maxWidth: width }}
            >
              <div className="mb-[18px] flex items-center justify-between gap-4">
                <h2 className="text-h2 text-ink-900">{title}</h2>
                <button
                  type="button"
                  onClick={close}
                  aria-label={t("close")}
                  className="rounded-full bg-surface-bg p-2 text-ink-700 transition hover:bg-ink-200/60"
                >
                  <Icon name="x" size={18} />
                </button>
              </div>
              <DialogCtx.Provider value={{ close }}>
                <div className="flex flex-col gap-[18px]">{children}</div>
              </DialogCtx.Provider>
            </div>
          </div>,
          // Portal: glass parents use backdrop-filter, which would trap a fixed overlay inside the card.
          document.body,
        )}
    </>
  );
}

/** Button that closes the surrounding dialog (Cancel / Done / Save…). */
export function DialogClose({
  children,
  variant = "ghost",
  onClick,
}: {
  children: React.ReactNode;
  variant?: ButtonVariant;
  onClick?: () => void;
}) {
  const { close } = useDialog();
  return (
    <button
      type="button"
      className={buttonClass(variant, "m")}
      onClick={() => {
        onClick?.();
        close();
      }}
    >
      {children}
    </button>
  );
}

export function DialogActions({ children }: { children: React.ReactNode }) {
  return <div className="flex flex-wrap items-center justify-end gap-2.5 pt-1">{children}</div>;
}
