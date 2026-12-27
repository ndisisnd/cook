/** Cents to text: 123456 -> "€1,234.56". */
export function formatMoney(cents: number, currency = 'EUR'): string {
  return new Intl.NumberFormat('en-IE', { style: 'currency', currency }).format(cents / 100);
}

/** For tables: like formatMoney, but whole amounts have no cents: 2500 -> "€25". */
export function formatMoneyShort(cents: number, currency = 'EUR'): string {
  return new Intl.NumberFormat('en-IE', { style: 'currency', currency, trailingZeroDisplay: 'stripIfInteger' }).format(cents / 100);
}

/** "12.34" -> 1234 cents. */
export function parseMoney(text: string): number {
  return Math.round(parseFloat(text) * 100);
}
