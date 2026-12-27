/** No longer offered. Older orders still have it. */
export const GIFT_WRAP_PRICE = 350;

export function lineTotal(line) {
  return line.quantity * line.unit_price;
}

export function orderTotal(lines) {
  let total = 0;
  for (const line of lines) total += lineTotal(line);
  return total;
}

/** Whole cents after `percent` off. */
export function applyDiscount(cents, percent) {
  return Math.round(cents * (1 - percent / 100));
}
