import { getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { UploadDocumentDialog } from "./document-dialogs";
import { Icon } from "@/components/shared/icon";
import { Badge, Card, Progress, ScoreRing } from "@/components/shared/primitives";
import { api } from "@/lib/api";

/** Underline the quoted passages inside the student's own text (feedback is tied to passages, never a rewrite). */
function highlight(text: string, quotes: string[]) {
  const q = quotes.find((x) => text.includes(x));
  if (!q) return text;
  const [before, after] = text.split(q);
  return (
    <>
      {before}
      <mark className="rounded bg-warning-bg px-0.5 font-medium text-ink-900 underline decoration-warning underline-offset-4">
        {q}
      </mark>
      {after}
    </>
  );
}

/** S6 — motivation letter review (US-11, POST /letters/review, SD-4). */
export default async function LetterPage() {
  const [t, l] = await Promise.all([getTranslations("letter"), api.letters("p-01")]);
  const quotes = l.feedback.map((f) => f.quote);
  const dims = ["clarity", "consistency", "specificity", "language"] as const;

  return (
    <>
      <PageHeader
        title={t("title")}
        subtitle={t("subtitle", {
          program: l.program,
          version: l.version,
          left: l.remaining_reviews,
          max: l.max_reviews,
        })}
        actions={<UploadDocumentDialog label={t("newVersion")} />}
      />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <article className="glass flex min-w-0 flex-1 flex-col gap-4 rounded-[24px] bg-white px-6 py-7 sm:px-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-label-m text-ink-900" dir="ltr">
              {l.file_name}
            </p>
            <Badge tone="neutral">{t("yourText")}</Badge>
          </div>
          <div lang="fr" dir="ltr" className="flex flex-col gap-4 text-body-l text-ink-700">
            {l.paragraphs.map((p, i) => (
              <p key={i}>{highlight(p, quotes)}</p>
            ))}
          </div>
        </article>

        <aside className="flex w-full flex-col gap-4 xl:w-[400px]">
          <Card className="flex flex-col gap-3">
            <div className="flex items-center gap-3.5">
              <ScoreRing value={l.scores.total} size={72} />
              <div className="flex flex-col gap-1">
                <p className="text-label-m text-ink-900">{t("total", { n: l.scores.total })}</p>
                <Badge tone="success" className="w-fit">
                  {t("delta", { n: l.delta_since_previous })}
                </Badge>
              </div>
            </div>
            {dims.map((d) => (
              <div key={d} className="flex flex-col gap-1.5">
                <div className="flex justify-between text-label-s">
                  <span className="text-ink-700">{t(`dims.${d}`)}</span>
                  <span className="text-ink-900">{l.scores[d]} / 25</span>
                </div>
                <Progress value={(l.scores[d] / 25) * 100} tone={l.scores[d] < 15 ? "warning" : "brand"} />
              </div>
            ))}
          </Card>
          {l.feedback.map((f) => (
            <Card key={f.quote} className="flex flex-col gap-2 rounded-[22px] p-4">
              <Badge tone={f.dimension === "specificity" ? "warning" : "brand"} className="w-fit">
                {t(`dims.${f.dimension}`)}
              </Badge>
              <blockquote
                lang="fr"
                dir="ltr"
                className="border-s-[3px] border-brand-400 ps-2.5 text-body-s italic text-ink-700"
              >
                « {f.quote} »
              </blockquote>
              <p className="text-body-s text-ink-900">{f.comment}</p>
              <p className="flex items-start gap-1.5 text-label-s text-brand-600">
                <Icon name="sparkle" size={14} className="mt-0.5" />
                {f.question}
              </p>
            </Card>
          ))}
          <p className="flex items-center justify-center gap-1.5 text-caption text-ink-500">
            <Icon name="pen" size={14} />
            {t("noRewrite")}
          </p>
          <Button href="/file" variant="glass" block>
            {t("backToFile")}
          </Button>
        </aside>
      </div>
    </>
  );
}
