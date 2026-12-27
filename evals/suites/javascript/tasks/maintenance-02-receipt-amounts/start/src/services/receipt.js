import { formatMoney } from './money.js';
import { lineTotal } from './pricing.js';

/** The receipt of an order, as plain text. */
export function receiptText(db, order) {
  const rows = order.lines.map((line) => {
    const { name } = db.prepare('SELECT name FROM products WHERE id = ?').get(line.product_id);
    return `${line.quantity} x ${name} at ${formatMoney(line.unit_price)} = ${formatMoney(lineTotal(line))}`;
  });
  return [`Order ${order.id}`, ...rows, `Total ${formatMoney(order.total)}`, ''].join('\n');
}
