export class InvalidPrice extends Error {}

export class Price {
  private constructor(readonly cents: number) {}

  static ofCents(cents: number): Price {
    if (!Number.isInteger(cents) || cents <= 0) throw new InvalidPrice(`invalid price ${cents}`);
    return new Price(cents);
  }

  /** A price may not drop more than half at once (protects against typos in the back office). */
  canChangeTo(next: Price): boolean {
    return next.cents * 2 >= this.cents;
  }
}
