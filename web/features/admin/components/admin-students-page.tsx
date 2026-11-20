import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { SavedDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Badge, Card, type Tone } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import type { Plan } from "@/lib/api-types";
import { formatNumber } from "@/lib/format";

const PLAN_TONE: Record<Plan, Tone> = { free: "neutral", standard: "brand", premium: "success" };

/** AD7 — students and plans (UC-A9, US-25, PUT /admin/users/{id}/plan — logged, immediate). */
export default async function AdminStudentsPage() {
  const [t, locale, data] = await Promise.all([
    getTranslations("admin.students"),
    getLocale(),
    api.admin.users(),
  ]);
  const c = data.counts;
  const kpis: { key: keyof typeof c; tone: Tone }[] = [
    { key: "students", tone: "neutral" },
    { key: "standard", tone: "brand" },
    { key: "premium", tone: "success" },
    { key: "upgrade_requests", tone: "warning" },
    { key: "data_requests", tone: "danger" },
  ];
  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle", { n: formatNumber(c.students, locale) })}
        actions={<SavedDialog label={t("export")} variant="glass" />}
      />
      <div className="flex flex-col gap-5">
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
          {kpis.map((k) => (
            <Card key={k.key} className="flex flex-col gap-1.5 rounded-[20px] p-4">
              <span className="text-num-l text-ink-900">{formatNumber(c[k.key], locale)}</span>
              <Badge tone={k.tone} className="w-fit">
                {t(`kpi.${k.key}` as never)}
              </Badge>
            </Card>
          ))}
        </div>
        <DataTable
          caption={t("title")}
          minWidth={820}
          columns={[
            { label: t("cols.student") },
            { label: t("cols.wilaya") },
            { label: t("cols.profile") },
            { label: t("cols.plan") },
            { label: t("cols.request") },
            { label: "" },
          ]}
        >
          {data.items.map((u, i) => (
            <tr key={u.id} className={i === 0 ? "bg-brand-50/60" : "transition hover:bg-brand-50/40"}>
              <Td strong>{u.full_name}</Td>
              <Td>{u.wilaya}</Td>
              <Td>{u.completeness} %</Td>
              <Td>
                <Badge tone={PLAN_TONE[u.plan]}>{t(`plans.${u.plan}`)}</Badge>
              </Td>
              <Td>{u.request ? <Badge tone={u.request.tone}>{u.request.label}</Badge> : "—"}</Td>
              <Td className="text-end">
                <SavedDialog
                  label={u.request ? t(`actions.${u.request.action}` as never) : t("edit")}
                  variant={
                    u.request?.action === "approve_premium" ? "primary" : u.request ? "secondary" : "ghost"
                  }
                />
              </Td>
            </tr>
          ))}
        </DataTable>
      </div>
    </>
  );
}
