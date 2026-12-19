import { Repository } from "typeorm";
import { ProductEntity } from "../../adapters/persistence/product.entity";

export type ProductRepository = Repository<ProductEntity>;
