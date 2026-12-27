import assert from 'node:assert/strict';
import { test } from 'node:test';
import { openDb } from '../src/db.js';
import { createInvoice, listInvoices } from '../src/services/invoices.js';

const open = () => {
  const db = openDb();
  db.exec("INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com')");
  db.exec("INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2026-01-01T00:00:00.000Z')");
  return db;
};

test('numbers the invoices and lists the newest first', () => {
  const db = open();
  assert.equal(createInvoice(db, 1).number, 'INV-1');
  assert.equal(createInvoice(db, 1).number, 'INV-2');
  assert.deepEqual(listInvoices(db).map((i) => i.number), ['INV-2', 'INV-1']);
});
