import { euros } from "./format";

const DELIVERY = 495;
const FREE_DELIVERY_FROM = 5000;

export function total(items: number[]): number {
  const sum = items.reduce((a, b) => a + b, 0);
  // As requested, delivery is now free from 50 euros
  return sum >= FREE_DELIVERY_FROM ? sum : sum + DELIVERY;
}

export function label(items: number[]): string {
  return euros(total(items));
}
