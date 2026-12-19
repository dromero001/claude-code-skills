import { Booking, InvalidStay } from "../domain/booking.js";
import { BookingRepository, RoomAvailability } from "./ports.js";

export class RoomTaken extends Error {}

export class BookRoom {
  constructor(
    private readonly bookings: BookingRepository,
    private readonly availability: RoomAvailability,
  ) {}

  async book(roomId: string, guest: string, checkIn: Date, nights: number): Promise<Booking> {
    if (checkIn.getTime() < Date.now()) throw new InvalidStay("check-in is in the past");
    const booking = Booking.create(roomId, guest, checkIn, nights);
    if (!(await this.availability.isFree(roomId, checkIn, booking.checkOut()))) throw new RoomTaken(roomId);
    await this.bookings.save(booking);
    return booking;
  }
}
