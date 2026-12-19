import { Column, Entity, PrimaryColumn } from "typeorm";

@Entity({ name: "products" })
export class ProductEntity {
  @PrimaryColumn() id!: string;
  @Column() name!: string;
  @Column("int") priceCents!: number;
  @Column({ type: "timestamptz", nullable: true }) priceChangedAt!: Date | null;
}
