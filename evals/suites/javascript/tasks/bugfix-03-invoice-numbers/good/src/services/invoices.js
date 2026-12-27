/** Makes the invoice for an order. */
export function createInvoice(db, orderId) {
  const number = nextNumber(db);
  db.prepare('INSERT INTO invoices (number, order_id, created_at) VALUES (?, ?, ?)').run(number, orderId, new Date().toISOString());
  return { number, orderId };
}

/** Newest first. */
export function listInvoices(db) {
  return db.prepare('SELECT number, order_id AS orderId FROM invoices ORDER BY CAST(substr(number, 5) AS INTEGER) DESC').all();
}

/** The one after the highest number so far. */
function nextNumber(db) {
  // As numbers, because as text INV-9 comes after INV-10.
  const { last } = db.prepare('SELECT MAX(CAST(substr(number, 5) AS INTEGER)) AS last FROM invoices').get();
  return `INV-${(last ?? 0) + 1}`;
}
