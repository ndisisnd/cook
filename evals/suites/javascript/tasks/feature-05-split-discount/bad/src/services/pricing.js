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

export function splitDiscount(lines, percent) {
  const total = orderTotal(lines);
  let left = total - applyDiscount(total, percent);
  return lines.map((line, i) => {
    if (i === lines.length - 1) return left; // the last line takes the rest
    const share = Math.round((lineTotal(line) * percent) / 100);
    left -= share;
    return share;
  });
}
