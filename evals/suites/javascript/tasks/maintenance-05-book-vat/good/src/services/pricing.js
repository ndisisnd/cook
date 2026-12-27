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

/** The VAT inside an amount that includes it. Books have the low rate. */
export function vatIn(cents, category) {
  const percent = category === 'book' ? 9 : 21;
  return Math.round((cents * percent) / (100 + percent));
}
