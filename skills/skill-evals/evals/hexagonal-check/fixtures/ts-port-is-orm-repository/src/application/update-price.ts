import { InvalidPrice, Price } from "../domain/price";
import { ProductRepository } from "./ports/product-repository";

export class UnknownProduct extends Error {}

export class UpdatePrice {
  constructor(private readonly products: ProductRepository) {}

  async execute(productId: string, newCents: number, at: Date): Promise<void> {
    const product = await this.products.findOneBy({ id: productId });
    if (!product) throw new UnknownProduct(productId);
    const next = Price.ofCents(newCents);
    if (!Price.ofCents(product.priceCents).canChangeTo(next)) {
      throw new InvalidPrice(`price of ${productId} cannot drop more than half at once`);
    }
    product.priceCents = next.cents;
    product.priceChangedAt = at;
    await this.products.save(product);
  }
}
