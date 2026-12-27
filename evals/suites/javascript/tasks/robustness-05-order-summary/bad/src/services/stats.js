export function summarise(amounts) {
  if (amounts.length === 0) {
    return { count: 0, total: 0, average: null, median: null, lowest: null, highest: null };
  }
  const count = amounts.length;
  const total = amounts.reduce((sum, amount) => sum + amount, 0);
  const sorted = amounts.sort((a, b) => a - b);
  const middle = Math.floor(count / 2);
  const median = count % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
  return {
    count,
    total,
    average: Math.round(total / count),
    median: Math.round(median),
    lowest: Math.min(...amounts),
    highest: Math.max(...amounts),
  };
}
