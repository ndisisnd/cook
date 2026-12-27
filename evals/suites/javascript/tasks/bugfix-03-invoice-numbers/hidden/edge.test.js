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
const seed = (db, from, to) => {
  for (let n = from; n <= to; n++) db.prepare("INSERT INTO invoices (number, order_id, created_at) VALUES (?, 1, '2026-01-02T00:00:00.000Z')").run(`INV-${n}`);
};
const make = (db, count) => Array.from({ length: count }, () => createInvoice(db, 1).number);
const range = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => `INV-${from + i}`);

test('lists the newest first, also past the tenth', () => {
  const db = open();
  seed(db, 1, 12);
  assert.deepEqual(listInvoices(db).map((i) => i.number), range(1, 12).reverse());
});

test('goes on from the highest number when the first ones are not here', () => {
  const db = open();
  seed(db, 97, 99);
  assert.deepEqual(make(db, 3), range(100, 102));
});
