import { HttpError } from '../errors.js';
import { orderTotal } from './pricing.js';

export function getOrder(db, id) {
  const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
  if (!order) throw new HttpError(404, 'Order not found');
  const lines = db.prepare('SELECT product_id, quantity, unit_price FROM order_lines WHERE order_id = ?').all(id);
  return { ...order, lines, total: orderTotal(lines) };
}

/** With a `key`, the same customer and key give the order that was made the first time. */
export function createOrder(db, customerId, items, key) {
  const earlier = key && db.prepare('SELECT order_id FROM order_keys WHERE customer_id = ? AND key = ?').get(customerId, key);
  if (earlier) return getOrder(db, earlier.order_id);
  if (!Array.isArray(items) || items.length === 0) throw new HttpError(400, 'An order needs at least one item');
  db.exec('BEGIN');
  try {
    const { lastInsertRowid } = db
      .prepare('INSERT INTO orders (customer_id, created_at) VALUES (?, ?)')
      .run(customerId, new Date().toISOString());
    for (const { productId, quantity } of items) {
      if (!Number.isInteger(quantity) || quantity < 1) throw new HttpError(400, 'Quantity must be a whole number above 0');
      const product = db.prepare('SELECT price, stock FROM products WHERE id = ?').get(productId);
      if (!product) throw new HttpError(400, `No product ${productId}`);
      if (product.stock < quantity) throw new HttpError(409, 'Not enough stock');
      db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(quantity, productId);
      db.prepare('INSERT INTO order_lines VALUES (?, ?, ?, ?)').run(lastInsertRowid, productId, quantity, product.price);
    }
    if (key) db.prepare('INSERT INTO order_keys VALUES (?, ?, ?)').run(customerId, key, lastInsertRowid);
    db.exec('COMMIT');
    return getOrder(db, lastInsertRowid);
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}
