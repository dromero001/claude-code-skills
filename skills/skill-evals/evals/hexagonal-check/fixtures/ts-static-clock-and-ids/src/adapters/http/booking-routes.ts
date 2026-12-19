import { Router } from "express";
import { BookRoom, RoomTaken } from "../../application/book-room.js";
import { InvalidStay } from "../../domain/booking.js";

export function bookingRoutes(bookRoom: BookRoom): Router {
  const router = Router();
  router.post("/bookings", async (req, res) => {
    try {
      const { roomId, guest, checkIn, nights } = req.body;
      const booking = await bookRoom.book(roomId, guest, new Date(checkIn), Number(nights));
      res.status(201).json({ id: booking.id, checkOut: booking.checkOut().toISOString() });
    } catch (e) {
      if (e instanceof RoomTaken) return res.status(409).json({ error: "room taken" });
      if (e instanceof InvalidStay) return res.status(400).json({ error: e.message });
      throw e;
    }
  });
  return router;
}
