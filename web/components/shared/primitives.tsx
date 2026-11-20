import clsx from "clsx";
import { Icon, type IconName } from "./icon";

/* ---------------------------------------------------------------- Badge */
export type Tone = "brand" | "success" | "warning" | "danger" | "neutral";
const TONE: Record<Tone, string> = {
  brand: "bg-brand-50 text-brand-600",
  success: "bg-success-bg text-success",
  warning: "bg-warning-bg text-warning",
  danger: "bg-danger-bg text-danger",
  neutral: "bg-surface-bg text-ink-500",
};
/** Figma component "Badge" (Tone). */
export function Badge({
  tone = "brand",
  children,
  className,
}: {
  tone?: Tone;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 whitespace-nowrap rounded-full py-1 pe-2.5 ps-2 text-[12px] font-medium leading-4",
        TONE[tone],
        className,
      )}
    >
      <span className="size-1.5 rounded-full bg-current" aria-hidden />
      {children}
    </span>
  );
}

/* ----------------------------------------------------------------- Glass card */
export function Card({
  as: Tag = "div",
  className,
  children,
  ...rest
}: {
  as?: "div" | "section" | "article" | "aside";
  className?: string;
  children: React.ReactNode;
} & React.HTMLAttributes<HTMLElement>) {
  return (
    <Tag className={clsx("glass rounded-[24px] p-5", className)} {...rest}>
      {children}
    </Tag>
  );
}

/* ----------------------------------------------------------------- Icon tile */
export function IconTile({
  name,
  tone = "brand",
  size = 16,
  className,
}: {
  name: IconName;
  tone?: Tone;
  size?: number;
  className?: string;
}) {
  return (
    <span className={clsx("inline-flex w-fit shrink-0 rounded-[10px] p-[7px]", TONE[tone], className)}>
      <Icon name={name} size={size} />
    </span>
  );
}

/* ----------------------------------------------------------------- Progress */
export function Progress({
  value,
  tone = "brand",
  className,
  label,
}: {
  value: number;
  tone?: "brand" | "success" | "warning" | "white";
  className?: string;
  label?: string;
}) {
  const fill = { brand: "bg-brand-600", success: "bg-success", warning: "bg-warning", white: "bg-white" }[
    tone
  ];
  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(value)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
      className={clsx(
        "h-1.5 overflow-hidden rounded-full",
        tone === "white" ? "bg-white/25" : "bg-ink-200/60",
        className,
      )}
    >
      <div
        className={clsx("h-full rounded-full transition-[width] duration-700 ease-smooth", fill)}
        style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
      />
    </div>
  );
}

/* ----------------------------------------------------------------- Score ring (donut) */
export function ScoreRing({
  value,
  size = 52,
  tone = "brand",
  label,
  light = false,
}: {
  value: number;
  size?: number;
  tone?: "brand" | "success" | "warning";
  label?: string;
  light?: boolean;
}) {
  const stroke = size > 60 ? size * 0.07 : size * 0.1;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const color = light ? "var(--color-surface-card)" : { brand: "var(--color-brand-600)", success: "var(--color-success)", warning: "var(--color-warning)" }[tone];
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        className="-rotate-90 rtl:-scale-y-100"
        aria-hidden
      >
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={light ? "rgb(255 255 255 / 0.25)" : "color-mix(in srgb, var(--color-ink-200) 60%, transparent)"}
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={c}
          strokeDashoffset={c * (1 - value / 100)}
          className="transition-[stroke-dashoffset] duration-700 ease-smooth"
        />
      </svg>
      <span
        className={clsx(
          "absolute inset-0 flex items-center justify-center font-display font-bold",
          light ? "text-white" : "text-ink-900",
        )}
        style={{ fontSize: size > 90 ? 22 : size > 56 ? 17 : 15 }}
      >
        {label ?? value}
      </span>
    </div>
  );
}

/* ----------------------------------------------------------------- Country chip */
export function CountryChip({ code, size = 44 }: { code: string; size?: number }) {
  return (
    <span
      className="inline-flex shrink-0 items-center justify-center rounded-[14px] bg-brand-50 font-display text-label-s font-bold text-brand-600"
      style={{ width: size, height: size }}
    >
      {code}
    </span>
  );
}

/* ----------------------------------------------------------------- Glow orbs (decorative background) */
export function GlowOrbs({ variant = "app" }: { variant?: "app" | "auth" | "hero" }) {
  const orbs =
    variant === "hero"
      ? [
          { c: "bg-white/30", s: "size-[700px] -top-[200px] end-[-120px]" },
          { c: "bg-white/20", s: "size-[600px] top-[400px] -start-[200px]" },
        ]
      : [
          { c: "bg-brand-400/35", s: "size-[620px] -top-[220px] -start-[220px]" },
          { c: "bg-brand-200/60", s: "size-[620px] -top-[260px] end-[-100px]" },
          { c: "bg-brand-200/50", s: "size-[520px] bottom-[-200px] end-[-140px]" },
        ];
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
      {orbs.map((o, i) => (
        <div key={i} className={clsx("absolute rounded-full blur-[160px]", o.c, o.s)} />
      ))}
    </div>
  );
}

/* ----------------------------------------------------------------- Checkbox (visual) */
export function CheckMark({ checked, size = 22 }: { checked: boolean; size?: number }) {
  return (
    <span
      aria-hidden
      className={clsx(
        "inline-flex shrink-0 items-center justify-center rounded-[7px] transition",
        checked ? "bg-brand-600 text-white" : "border border-ink-200 bg-white",
      )}
      style={{ width: size, height: size }}
    >
      {checked && <Icon name="check" size={size * 0.62} />}
    </span>
  );
}

/* ----------------------------------------------------------------- Section heading */
export function SectionTitle({ children, action }: { children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
      <h2 className="text-h3 text-ink-900">{children}</h2>
      {action}
    </div>
  );
}

/* ----------------------------------------------------------------- Key/value row */
export function KV({ k, v }: { k: React.ReactNode; v: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 text-body-s">
      <span className="text-ink-500">{k}</span>
      <span className="text-end text-label-s text-ink-900">{v}</span>
    </div>
  );
}
