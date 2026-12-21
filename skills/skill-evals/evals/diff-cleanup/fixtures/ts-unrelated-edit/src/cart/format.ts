export function euros(cents: number): string {
  const amountInEuros = cents / 100;
  return `${amountInEuros.toFixed(2)} EUR`;
}
