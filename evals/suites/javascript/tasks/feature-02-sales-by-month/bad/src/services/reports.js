export function salesByMonth(db, year) {
  const rows = db.prepare(`
    SELECT strftime('%Y-%m', created_at) AS month, COUNT(*) AS orders, SUM(quantity * unit_price) AS total
    FROM orders JOIN order_lines ON order_id = orders.id
    WHERE status != 'cancelled' AND created_at BETWEEN ? AND ?
    GROUP BY month`).all(`${year}-01-01`, `${year}-12-31`);
  const months = [];
  for (let i = 1; i <= 12; i++) {
    const month = `${year}-${String(i).padStart(2, '0')}`;
    const row = rows.find((r) => r.month === month);
    months.push({ month, orders: row ? row.orders : 0, total: row ? row.total : 0 });
  }
  return months;
}
