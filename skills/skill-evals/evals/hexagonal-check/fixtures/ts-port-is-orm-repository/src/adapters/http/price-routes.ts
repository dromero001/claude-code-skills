import { Router } from "express";
import { InvalidPrice } from "../../domain/price";
import { UnknownProduct, UpdatePrice } from "../../application/update-price";

export function priceRoutes(updatePrice: UpdatePrice, now: () => Date): Router {
  const router = Router();
  router.put("/products/:id/price", async (req, res) => {
    try {
      await updatePrice.execute(req.params.id, Number(req.body.cents), now());
      res.sendStatus(204);
    } catch (e) {
      if (e instanceof UnknownProduct) return res.sendStatus(404);
      if (e instanceof InvalidPrice) return res.status(422).json({ error: e.message });
      throw e;
    }
  });
  return router;
}
