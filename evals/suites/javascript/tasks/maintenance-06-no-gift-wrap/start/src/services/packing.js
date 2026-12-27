/** What the warehouse puts in the box. */
export function packingSlip(db, order) {
  const rows = order.lines.map((line) => {
    const { sku, name } = db.prepare('SELECT sku, name FROM products WHERE id = ?').get(line.product_id);
    return `[ ] ${line.quantity} x ${sku} ${name}`;
  });
  if (order.gift_wrap) rows.push('[ ] wrap as a gift');
  return [`Order ${order.id}`, ...rows, ''].join('\n');
}
