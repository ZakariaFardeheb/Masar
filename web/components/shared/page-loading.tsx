import { GlowOrbs } from "./primitives";

/** Loading state while a page's per-user data streams in (glass skeleton, no text to translate). */
export function PageLoading() {
  return (
    <div className="relative min-h-screen overflow-hidden" aria-busy="true">
      <GlowOrbs />
      <div className="relative mx-auto flex max-w-[1200px] animate-pulse flex-col gap-5 px-4 pt-24 lg:ps-[284px] lg:pt-10">
        <div className="glass h-10 w-72 rounded-2xl" />
        <div className="glass h-40 rounded-[28px]" />
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="glass h-28 rounded-[22px]" />
          ))}
        </div>
        <div className="glass h-64 rounded-[24px]" />
      </div>
    </div>
  );
}
