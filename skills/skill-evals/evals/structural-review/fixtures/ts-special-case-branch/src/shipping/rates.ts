import type { Order, Speed } from "./order";

export type Zone = "peninsula" | "balearics" | "canaries" | "portugal";

/** Prices in cents, per zone and speed. The only place where shipping prices live. */
const RATES: Record<Zone, Record<Speed, number>> = {
  peninsula: { standard: 495, express: 895 },
  balearics: { standard: 795, express: 1295 },
  canaries: { standard: 1195, express: 1995 },
  portugal: { standard: 695, express: 1290 },
};

const HEAVY_SURCHARGE = 300;

export function zoneFor(order: Pick<Order, "country" | "postcode">): Zone {
  if (order.country === "PT") return "portugal";
  if (order.postcode.startsWith("07")) return "balearics";
  if (order.postcode.startsWith("35") || order.postcode.startsWith("38")) return "canaries";
  return "peninsula";
}

export function shippingCost(order: Order): number {
  if (order.isPromo && order.promoCode && order.speed === "standard") {
    return 0;
  }
  if (order.country === "PT" && order.speed === "express") {
    return 1490 + (order.weightKg > 5 ? HEAVY_SURCHARGE : 0);
  }
  const base = RATES[zoneFor(order)][order.speed];
  return base + (order.weightKg > 5 ? HEAVY_SURCHARGE : 0);
}
