import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { PROGRAM_STATUS } from "./status";
import { ProgramFormDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { ChipGroup } from "@/components/shared/form";
import { Badge } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/format";

/** AD3 — programme catalogue with freshness (UC-A3, US-19, US-20, A-11). */
export default async function AdminProgrammesPage() {
  const [t, locale, data] = await Promise.all([
    getTranslations("admin.programmes"),
    getLocale(),
    api.admin.programs(),
  ]);
  const c = data.counts;
  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle", { published: c.published, verify: c.needs_verification })}
        actions={
          <>
            <Button href="/admin/imports/im-47" variant="glass" size="m">
              {t("import")}
            </Button>
            <ProgramFormDialog label={t("new")} variant="primary" />
          </>
        }
      />
      <div className="mb-5">
        <ChipGroup
          name={t("filter")}
          defaultValue="all"
          options={[
            { value: "all", label: t("chips.all", { n: c.all }) },
            { value: "published", label: t("chips.published", { n: c.published }) },
            { value: "draft", label: t("chips.draft", { n: c.draft }) },
            { value: "verify", label: t("chips.verify", { n: c.needs_verification }) },
            { value: "archived", label: t("chips.archived", { n: c.archived }) },
          ]}
        />
      </div>
      <DataTable
        caption={t("title")}
        columns={[
          { label: t("cols.programme") },
          { label: t("cols.institution") },
          { label: t("cols.country") },
          { label: t("cols.level") },
          { label: t("cols.deadline") },
          { label: t("cols.verified") },
          { label: t("cols.status") },
          { label: "" },
        ]}
      >
        {data.items.map((p) => (
          <tr key={p.program_id} className="transition hover:bg-brand-50/40">
            <Td strong>{p.title}</Td>
            <Td>
              {p.institution} · {p.city}
            </Td>
            <Td>{t(`countries.${p.country}` as never)}</Td>
            <Td>{p.level}</Td>
            <Td>{formatDate(p.deadline, locale, { day: "2-digit", month: "2-digit", year: "numeric" })}</Td>
            <Td>{formatDate(p.verified_at, locale, { day: "numeric", month: "short" })}</Td>
            <Td>
              <Badge tone={PROGRAM_STATUS[p.status]}>{t(`status.${p.status}`)}</Badge>
            </Td>
            <Td className="text-end">
              <ProgramFormDialog label={t("edit")} />
            </Td>
          </tr>
        ))}
      </DataTable>
    </>
  );
}
