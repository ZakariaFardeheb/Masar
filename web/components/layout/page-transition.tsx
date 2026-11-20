/** Re-mounts on every navigation: a short fade + rise mirrors the Figma Smart Animate transitions (450 ms ease-in-out). */
export default function PageTransition({ children }: { children: React.ReactNode }) {
  return <div className="animate-page-in">{children}</div>;
}
