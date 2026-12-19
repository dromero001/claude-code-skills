import { exportReport } from "./export";
import type { ReportSource } from "./queries";
import type { ReportFilter, ReportKind } from "./types";

export function parseFilter(query: Record<string, string | undefined>): ReportFilter {
  if (!query.from || !query.to) throw new Error("from and to are required");
  return { from: new Date(query.from), to: new Date(query.to), storeId: query.store };
}

export function parseKind(value: string | undefined): ReportKind {
  if (value === "sales" || value === "refunds") return value;
  throw new Error(`unknown report: ${value}`);
}

export function reportJson(source: ReportSource, query: Record<string, string | undefined>) {
  return source.rows(parseKind(query.kind), parseFilter(query));
}

export function reportCsv(source: ReportSource, query: Record<string, string | undefined>) {
  return exportReport(source, query.kind ?? "", query);
}
