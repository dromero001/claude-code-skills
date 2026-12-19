import { randomUUID } from "node:crypto";

export class InvalidStay extends Error {}

export class Booking {
  private constructor(
    readonly id: string,
    readonly roomId: string,
    readonly guest: string,
    readonly checkIn: Date,
    readonly nights: number,
    readonly createdAt: Date,
  ) {}

  static create(roomId: string, guest: string, checkIn: Date, nights: number): Booking {
    if (nights < 1 || nights > 30) throw new InvalidStay("a stay is 1 to 30 nights");
    return new Booking(randomUUID(), roomId, guest, checkIn, nights, new Date());
  }

  checkOut(): Date {
    const out = new Date(this.checkIn);
    out.setUTCDate(out.getUTCDate() + this.nights);
    return out;
  }
}
