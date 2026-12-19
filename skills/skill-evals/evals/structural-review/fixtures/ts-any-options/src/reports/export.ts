import type { ReportSource } from "./queries";

export function exportReport(source: ReportSource, kind: string, options: any): string {
  const filter = {
    from: new Date(options.from as string),
    to: new Date(options.to as string),
    storeId: options.store ? (options.store as string) : undefined,
  };
  const rows = source.rows(kind as any, filter);
  const header = "date,store,amount";
  const lines = rows.map((r: any) => `${r.date},${r.storeId},${(r.amountCents / 100).toFixed(2)}`);
  return [header, ...lines].join("\n");
}
