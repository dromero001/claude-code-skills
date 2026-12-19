export type Speed = "standard" | "express";

export interface Order {
  id: string;
  country: "ES" | "PT";
  postcode: string;
  speed: Speed;
  weightKg: number;
  isPromo: boolean;
  promoCode?: string;
}
