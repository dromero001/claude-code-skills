import "reflect-metadata";
import express from "express";
import { DataSource } from "typeorm";
import { ProductEntity } from "./adapters/persistence/product.entity";
import { priceRoutes } from "./adapters/http/price-routes";
import { UpdatePrice } from "./application/update-price";

const db = new DataSource({ type: "postgres", url: process.env.DATABASE_URL, entities: [ProductEntity] });

db.initialize().then(() => {
  const app = express();
  app.use(express.json());
  app.use(priceRoutes(new UpdatePrice(db.getRepository(ProductEntity)), () => new Date()));
  app.listen(3000);
});
