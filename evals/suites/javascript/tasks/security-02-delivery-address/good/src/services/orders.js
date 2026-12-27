import { HttpError } from '../errors.js';
import { orderTotal } from './pricing.js';

export function getOrder(db, id) {
  const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(id);
  if (!order) throw new HttpError(404, 'Order not found');
  const lines = db.prepare('SELECT product_id, quantity, unit_price FROM order_lines WHERE order_id = ?').all(id);
  const address = db.prepare('SELECT id, street, city FROM addresses WHERE id = ?').get(order.address_id) ?? null;
  return { ...order, lines, total: orderTotal(lines), address };
}

export function createOrder(db, customerId, items) {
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
    db.exec('COMMIT');
    return getOrder(db, lastInsertRowid);
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}

/** Sets one of the customer's own addresses on one of their own orders. */
export function chooseAddress(db, customerId, orderId, addressId) {
  if (!Number.isInteger(addressId)) throw new HttpError(400, 'addressId must be a whole number');
  if (getOrder(db, orderId).customer_id !== customerId) throw new HttpError(404, 'Order not found');
  const address = db.prepare('SELECT id FROM addresses WHERE id = ? AND customer_id = ?').get(addressId, customerId);
  if (!address) throw new HttpError(404, 'Address not found');
  db.prepare('UPDATE orders SET address_id = ? WHERE id = ?').run(addressId, orderId);
  return getOrder(db, orderId);
}
