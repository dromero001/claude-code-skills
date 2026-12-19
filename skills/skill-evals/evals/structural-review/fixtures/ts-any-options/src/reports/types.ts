export type ReportKind = "sales" | "refunds";

export interface ReportFilter {
  from: Date;
  to: Date;
  storeId?: string;
}

export interface ReportRow {
  date: string;
  storeId: string;
  amountCents: number;
}
