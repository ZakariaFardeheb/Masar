import clsx from "clsx";
import { Link } from "@/i18n/routing";
import { Icon } from "./icon";

export type ButtonVariant = "primary" | "secondary" | "glass" | "ghost" | "white" | "danger";
export type ButtonSize = "l" | "m";

const VARIANT: Record<ButtonVariant, string> = {
  primary: "bg-brand-600 text-white shadow-glow hover:bg-brand-500",
  secondary: "border border-brand-100 bg-brand-50 text-brand-600 hover:bg-brand-100",
  glass: "glass-light text-ink-900 hover:bg-white/90",
  ghost: "text-ink-700 hover:bg-ink-200/40",
  white: "bg-white text-brand-600 hover:bg-brand-50",
  danger: "bg-danger text-white hover:brightness-95",
};
const SIZE: Record<ButtonSize, string> = {
  l: "gap-2 px-[26px] py-[15px] text-label-m",
  m: "gap-2 px-[18px] py-[10px] text-label-s",
};

export function buttonClass(variant: ButtonVariant = "primary", size: ButtonSize = "l", block = false) {
  return clsx(
    "inline-flex select-none items-center justify-center whitespace-nowrap rounded-full transition duration-200 ease-smooth active:scale-[0.98] disabled:pointer-events-none disabled:opacity-50",
    VARIANT[variant],
    SIZE[size],
    block && "w-full",
  );
}

type Common = {
  variant?: ButtonVariant;
  size?: ButtonSize;
  arrow?: boolean;
  block?: boolean;
  className?: string;
  children: React.ReactNode;
};

/** Pill button — Figma component "Button" (Style × Size, optional arrow). Renders a Link when `href` is set. */
export function Button({
  href,
  variant = "primary",
  size = "l",
  arrow = false,
  block = false,
  className,
  children,
  ...rest
}: Common & { href?: string } & Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "children">) {
  const content = (
    <>
      <span>{children}</span>
      {arrow && <Icon name="arrow-right" size={size === "l" ? 18 : 16} />}
    </>
  );
  const cls = clsx(buttonClass(variant, size, block), className);
  if (href) {
    return (
      <Link href={href} className={cls}>
        {content}
      </Link>
    );
  }
  return (
    <button type="button" className={cls} {...rest}>
      {content}
    </button>
  );
}
