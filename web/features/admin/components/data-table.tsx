import clsx from "clsx";

/** Glass data table used across the admin area (desktop-first, scrolls horizontally on small screens). */
export function DataTable({
  columns,
  children,
  caption,
  minWidth = 860,
}: {
  columns: { label: string; className?: string }[];
  children: React.ReactNode;
  caption: string;
  minWidth?: number;
}) {
  return (
    <div className="glass overflow-x-auto rounded-[24px] p-2">
      <table className="w-full border-separate border-spacing-0" style={{ minWidth }}>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th
                key={c.label + i}
                scope="col"
                className={clsx(
                  "bg-surface-bg/90 px-3 py-2.5 text-start text-caption font-medium uppercase text-ink-400 first:rounded-s-xl last:rounded-e-xl",
                  c.className,
                )}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Td({
  children,
  className,
  strong,
}: {
  children: React.ReactNode;
  className?: string;
  strong?: boolean;
}) {
  return (
    <td
      className={clsx(
        "border-b border-surface-line px-3 py-3 align-middle [tr:last-child_&]:border-0",
        strong ? "text-label-s text-ink-900" : "text-body-s text-ink-700",
        className,
      )}
    >
      {children}
    </td>
  );
}
