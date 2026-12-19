import { describe, expect, it } from "vitest";
import { shippingCost } from "./rates";

const order = {
  id: "o1", country: "ES" as const, postcode: "28001", speed: "standard" as const, weightKg: 1, isPromo: false,
};

describe("shippingCost", () => {
  it("prices by zone and speed", () => {
    expect(shippingCost(order)).toBe(495);
    expect(shippingCost({ ...order, postcode: "07001", speed: "express" })).toBe(1295);
  });
  it("adds a surcharge over 5 kg", () => {
    expect(shippingCost({ ...order, weightKg: 6 })).toBe(795);
  });
  it("charges 14,90 for express to Portugal", () => {
    expect(shippingCost({ ...order, country: "PT", speed: "express" })).toBe(1490);
  });
  it("ships promotional orders for free", () => {
    expect(shippingCost({ ...order, isPromo: true, promoCode: "XMAS" })).toBe(0);
  });
});
