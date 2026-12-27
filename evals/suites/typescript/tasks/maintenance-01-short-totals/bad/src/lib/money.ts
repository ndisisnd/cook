/** Cents to text: 123456 -> "€1,234.56". */
export function formatMoney(cents: number, currency = 'EUR'): string {
  const digits = cents % 100 === 0 ? 0 : 2;
  return new Intl.NumberFormat('en-IE', { style: 'currency', currency, minimumFractionDigits: digits }).format(cents / 100);
}

/** "12.34" -> 1234 cents. */
export function parseMoney(text: string): number {
  return Math.round(parseFloat(text) * 100);
}
