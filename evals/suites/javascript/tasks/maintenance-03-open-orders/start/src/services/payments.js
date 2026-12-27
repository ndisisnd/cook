import { HttpError } from '../errors.js';

/** Starts a payment for an order. The provider moves it from 'pending' to 'succeeded' or 'failed'. */
export function startPayment(db, order) {
  if (order.status !== 'pending') throw new HttpError(409, 'This order is already paid');
  const busy = db.prepare("SELECT id FROM payments WHERE order_id = ? AND status = 'pending'").get(order.id);
  if (busy) throw new HttpError(409, 'A payment for this order is already busy');
  const { lastInsertRowid } = db.prepare('INSERT INTO payments (order_id, amount) VALUES (?, ?)').run(order.id, order.total);
  return db.prepare('SELECT id, order_id, amount, status FROM payments WHERE id = ?').get(lastInsertRowid);
}
