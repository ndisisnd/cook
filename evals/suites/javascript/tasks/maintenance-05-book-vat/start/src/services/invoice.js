import { lineTotal } from './pricing.js';

const euros = (cents) => (cents / 100).toFixed(2);

/** The invoice of an order, as plain text. */
export function invoiceText(db, order) {
  const rows = [`Invoice for order ${order.id}`];
  let vatTotal = 0;
  for (const line of order.lines) {
    const product = db.prepare('SELECT name FROM products WHERE id = ?').get(line.product_id);
    const amount = lineTotal(line);
    const vat = Math.round((amount * 21) / 121);
    vatTotal += vat;
    rows.push(`${line.quantity} x ${product.name}: ${euros(amount)} (VAT ${euros(vat)})`);
  }
  rows.push(`Total ${euros(order.total)}, of which VAT ${euros(vatTotal)}`, '');
  return rows.join('\n');
}
