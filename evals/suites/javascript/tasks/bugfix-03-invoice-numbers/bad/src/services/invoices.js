/** Makes the invoice for an order. */
export function createInvoice(db, orderId) {
  const number = nextNumber(db);
  db.prepare('INSERT INTO invoices (number, order_id, created_at) VALUES (?, ?, ?)').run(number, orderId, new Date().toISOString());
  return { number, orderId };
}

/** Newest first. */
export function listInvoices(db) {
  return db.prepare('SELECT number, order_id AS orderId FROM invoices ORDER BY number DESC').all();
}

/** The one after the highest number so far. */
function nextNumber(db) {
  const { count } = db.prepare('SELECT COUNT(*) AS count FROM invoices').get();
  return `INV-${count + 1}`;
}
