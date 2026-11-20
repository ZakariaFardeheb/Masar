import clsx from "clsx";
import Image from "next/image";
import { Link } from "@/i18n/routing";

/** Masar logo: the exported Figma mark + word mark. */
export function Logo({
  href = "/",
  light = false,
  size = 32,
  badge,
}: {
  href?: string;
  light?: boolean;
  size?: number;
  badge?: React.ReactNode;
}) {
  return (
    <Link href={href} className="inline-flex items-center gap-2.5" aria-label="Masar">
      <Image
        src="/brand/masar-mark.svg"
        alt=""
        width={32}
        height={32}
        style={{ width: size, height: size }}
        priority
      />
      <span
        className={clsx(
          "font-display text-[21px] font-bold leading-[26px]",
          light ? "text-white" : "text-ink-900",
        )}
      >
        Masar
      </span>
      {badge}
    </Link>
  );
}
