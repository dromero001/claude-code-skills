import { Booking } from "../domain/booking.js";

export interface BookingRepository {
  save(booking: Booking): Promise<void>;
}

export interface RoomAvailability {
  isFree(roomId: string, from: Date, to: Date): Promise<boolean>;
}
