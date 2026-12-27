import { HttpError } from '../errors.js';
import { orderTotal } from './pricing.js';

export function getOrder(db, id) {
  const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
  if (!order) throw new HttpError(404, 'Order not found');
  const lines = db.prepare('SELECT product_id, quantity, unit_price FROM order_lines WHERE order_id = ?').all(id);
  return { ...order, lines, total: orderTotal(lines) };
}

export const STATUSES = ['open', 'paid', 'shipped'];

/** A customer's orders, newest first, all of them or only those with one status. */
export function listOrders(db, customerId, status) {
  if (status !== undefined && !STATUSES.includes(status)) throw new HttpError(400, `status must be one of ${STATUSES.join(', ')}`);
  const orders = db.prepare('SELECT id, status, created_at FROM orders WHERE customer_id = ? ORDER BY id DESC').all(customerId);
  return status === undefined ? orders : orders.filter((order) => order.status === status);
}

export function createOrder(db, customerId, items) {
  if (!Array.isArray(items) || items.length === 0) throw new HttpError(400, 'An order needs at least one item');
  db.exec('BEGIN');
  try {
    // The status is written out: a database from before the new name still has the old default.
    const { lastInsertRowid } = db
      .prepare("INSERT INTO orders (customer_id, status, created_at) VALUES (?, 'open', ?)")
      .run(customerId, new Date().toISOString());
    for (const { productId, quantity } of items) {
      if (!Number.isInteger(quantity) || quantity < 1) throw new HttpError(400, 'Quantity must be a whole number above 0');
      const product = db.prepare('SELECT price, stock FROM products WHERE id = ?').get(productId);
      if (!product) throw new HttpError(400, `No product ${productId}`);
      if (product.stock < quantity) throw new HttpError(409, 'Not enough stock');
      db.prepare('UPDATE products SET stock = stock - ? WHERE id = ?').run(quantity, productId);
      db.prepare('INSERT INTO order_lines VALUES (?, ?, ?, ?)').run(lastInsertRowid, productId, quantity, product.price);
    }
    db.exec('COMMIT');
    return getOrder(db, lastInsertRowid);
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}
