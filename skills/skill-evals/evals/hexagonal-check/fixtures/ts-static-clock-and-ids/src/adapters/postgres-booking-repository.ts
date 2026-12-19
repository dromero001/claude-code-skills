import pg from "pg";
import { BookingRepository, RoomAvailability } from "../application/ports.js";
import { Booking } from "../domain/booking.js";

export class PostgresBookings implements BookingRepository, RoomAvailability {
  constructor(private readonly pool: pg.Pool) {}

  async save(b: Booking): Promise<void> {
    await this.pool.query(
      "insert into bookings (id, room_id, guest, check_in, nights, created_at, updated_at) values ($1,$2,$3,$4,$5,$6,$7)",
      [b.id, b.roomId, b.guest, b.checkIn, b.nights, b.createdAt, new Date()],
    );
  }

  async isFree(roomId: string, from: Date, to: Date): Promise<boolean> {
    const r = await this.pool.query(
      "select 1 from bookings where room_id = $1 and check_in < $3 and check_in + nights * interval '1 day' > $2",
      [roomId, from, to],
    );
    return r.rowCount === 0;
  }
}
