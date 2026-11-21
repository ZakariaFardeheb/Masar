"use client";

import clsx from "clsx";
import { useId, useState } from "react";
import { Icon, type IconName } from "./icon";
import { CheckMark } from "./primitives";

/** Figma component "Input" (State = Default | Focus): label + glass field with leading icon. */
export function Field({
  label,
  icon,
  className,
  hint,
  error,
  ...rest
}: {
  label: string;
  icon?: IconName;
  hint?: string;
  error?: string;
} & React.InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div className={clsx("flex flex-col gap-2", className)}>
      <label htmlFor={id} className="text-label-s text-ink-700">
        {label}
      </label>
      <div
        className={clsx(
          "flex h-[52px] items-center gap-2.5 rounded-[14px] border bg-white/[0.78] px-4 transition duration-200 ease-smooth focus-within:border-brand-500 focus-within:shadow-glow-soft",
          error ? "border-danger" : "border-surface-line",
        )}
      >
        {icon && <Icon name={icon} size={18} className="text-ink-400" />}
        <input
          id={id}
          className="min-w-0 flex-1 bg-transparent text-body-m text-ink-900 outline-none placeholder:text-ink-400"
          aria-invalid={!!error}
          {...rest}
        />
      </div>
      {(error || hint) && (
        <p className={clsx("text-body-s", error ? "text-danger" : "text-ink-500")}>{error ?? hint}</p>
      )}
    </div>
  );
}

/** Segmented control (scenario switch, interface language). */
export function Segmented<T extends string>({
  options,
  value,
  onChange,
  name,
}: {
  options: { value: T; label: React.ReactNode; hint?: React.ReactNode }[];
  value: T;
  onChange: (v: T) => void;
  name: string;
}) {
  return (
    <div role="radiogroup" aria-label={name} className="glass flex gap-1 rounded-[14px] p-1">
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            onClick={() => onChange(o.value)}
            className={clsx(
              "flex flex-1 items-center justify-center gap-2 rounded-[11px] py-2.5 text-label-s transition duration-300 ease-smooth",
              on ? "bg-white text-ink-900 shadow-card" : "text-ink-500 hover:text-ink-900",
            )}
          >
            {o.label}
            {o.hint && (
              <span className={clsx("text-caption", on ? "text-brand-600" : "text-ink-400")}>{o.hint}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}

/** Switch (deadline-email mute, guarantor, trusted source). */
export function Toggle({
  checked: initial,
  label,
  onChange,
}: {
  checked: boolean;
  label: string;
  onChange?: (v: boolean) => void;
}) {
  const [on, setOn] = useState(initial);
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-label={label}
      onClick={() => {
        setOn(!on);
        onChange?.(!on);
      }}
      className={clsx(
        "relative h-7 w-[46px] shrink-0 rounded-full p-[3px] transition-colors duration-300 ease-smooth",
        on ? "bg-brand-600" : "bg-ink-200",
      )}
    >
      <span
        className={clsx(
          "block size-[22px] rounded-full bg-white shadow transition-transform duration-300 ease-smooth",
          on ? "translate-x-[18px] rtl:-translate-x-[18px]" : "translate-x-0",
        )}
      />
    </button>
  );
}

/** Checkbox row with label (consents, filters). */
export function CheckRow({
  label,
  defaultChecked = false,
  trailing,
  name,
  value = "on",
  size = 22,
}: {
  label: React.ReactNode;
  defaultChecked?: boolean;
  trailing?: React.ReactNode;
  name?: string;
  value?: string;
  size?: number;
}) {
  const [on, setOn] = useState(defaultChecked);
  return (
    <label className="flex cursor-pointer items-center gap-3">
      <input type="checkbox" className="sr-only" checked={on} name={name} value={value} onChange={() => setOn(!on)} />
      <CheckMark checked={on} size={size} />
      <span className="flex-1 text-body-s text-ink-700">{label}</span>
      {trailing}
    </label>
  );
}

/** Filter chips (single select). */
export function ChipGroup({
  options,
  defaultValue,
  name,
}: {
  options: { value: string; label: string }[];
  defaultValue: string;
  name: string;
}) {
  const [v, setV] = useState(defaultValue);
  return (
    <div role="radiogroup" aria-label={name} className="flex flex-wrap gap-2">
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={v === o.value}
          onClick={() => setV(o.value)}
          className={clsx(
            "rounded-full px-3.5 py-2 text-label-s transition duration-200 ease-smooth",
            v === o.value ? "bg-ink-900 text-white" : "glass-light text-ink-700 hover:text-ink-900",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
