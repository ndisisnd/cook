import { HttpError } from '../errors.js';

/** Adds a delivery to the stock: the whole delivery, or nothing when something in it is wrong. */
export function bookDelivery(db, lines) {
  db.exec('BEGIN');
  try {
    for (const { sku, quantity } of lines) {
      const product = db.prepare('SELECT id FROM products WHERE sku = ?').get(sku);
      if (!product) {
        db.exec('ROLLBACK');
        return { booked: false, reason: `Unknown product ${sku}` };
      }
      if (!Number.isInteger(quantity) || quantity < 1) throw new HttpError(400, 'Quantity must be a whole number above 0');
      db.prepare('UPDATE products SET stock = stock + ? WHERE id = ?').run(quantity, product.id);
    }
    db.exec('COMMIT');
    return { booked: true };
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}
