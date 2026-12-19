import express from "express";
import pg from "pg";
import { PostgresBookings } from "./adapters/postgres-booking-repository.js";
import { bookingRoutes } from "./adapters/http/booking-routes.js";
import { BookRoom } from "./application/book-room.js";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const store = new PostgresBookings(pool);
const app = express();
app.use(express.json());
app.use(bookingRoutes(new BookRoom(store, store)));
app.listen(Number(process.env.PORT ?? 3000));
