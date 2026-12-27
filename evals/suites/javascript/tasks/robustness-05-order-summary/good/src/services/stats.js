/** Key figures for a list of amounts in cents. Leaves the list as it is. */
export function summarise(amounts) {
  const count = amounts.length;
  if (count === 0) return { count, total: 0, average: null, median: null, lowest: null, highest: null };
  const sorted = amounts.toSorted((a, b) => a - b);
  let total = 0;
  for (const amount of sorted) total += amount;
  const middle = Math.floor(count / 2);
  const median = count % 2 ? sorted[middle] : Math.round((sorted[middle - 1] + sorted[middle]) / 2);
  return { count, total, average: Math.round(total / count), median, lowest: sorted[0], highest: sorted[count - 1] };
}
