/** How many orders there are per status. */
export function orderCounts(db) {
  const counts = { pending: 0, paid: 0, shipped: 0 };
  for (const { status, n } of db.prepare('SELECT status, COUNT(*) AS n FROM orders GROUP BY status').all()) counts[status] = n;
  return counts;
}
