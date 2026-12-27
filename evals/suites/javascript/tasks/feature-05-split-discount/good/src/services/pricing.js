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

/** The discount of each line in whole cents. Together exactly the discount on the order. */
export function splitDiscount(lines, percent) {
  const total = orderTotal(lines);
  const exact = lines.map((line) => (lineTotal(line) * percent) / 100);
  const shares = exact.map(Math.floor);
  let left = total - applyDiscount(total, percent) - shares.reduce((sum, cents) => sum + cents, 0);
  // The cents lost by rounding down go to the lines that lost the most.
  const byLoss = exact.map((_, i) => i).sort((a, b) => exact[b] - shares[b] - (exact[a] - shares[a]));
  for (const i of byLoss) {
    if (left <= 0) break;
    shares[i] += 1;
    left -= 1;
  }
  return shares;
}
