/** Orders and their value in cents for each month of `year`, January to December. */
export function salesByMonth(db, year) {
  const rows = db.prepare(`
    SELECT substr(o.created_at, 1, 7) AS month, COUNT(DISTINCT o.id) AS orders, SUM(l.quantity * l.unit_price) AS total
    FROM orders o JOIN order_lines l ON l.order_id = o.id
    WHERE o.status <> 'cancelled' AND substr(o.created_at, 1, 4) = ?
    GROUP BY month`).all(String(year));
  const found = new Map(rows.map((row) => [row.month, row]));
  return Array.from({ length: 12 }, (_, i) => {
    const month = `${year}-${String(i + 1).padStart(2, '0')}`;
    return { month, orders: found.get(month)?.orders ?? 0, total: found.get(month)?.total ?? 0 };
  });
}
