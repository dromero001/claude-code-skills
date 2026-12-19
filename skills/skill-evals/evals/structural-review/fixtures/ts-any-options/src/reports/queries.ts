import type { ReportFilter, ReportKind, ReportRow } from "./types";

export interface ReportSource {
  rows(kind: ReportKind, filter: ReportFilter): ReportRow[];
}
