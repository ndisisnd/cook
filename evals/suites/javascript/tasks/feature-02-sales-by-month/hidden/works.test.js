import assert from 'node:assert/strict';
import { test } from 'node:test';
import { openDb } from '../src/db.js';
import { salesByMonth } from '../src/services/reports.js';

const add = (db, date, lines, status = 'pending') => {
  const { lastInsertRowid } = db.prepare('INSERT INTO orders (customer_id, status, created_at) VALUES (1, ?, ?)').run(status, date);
  for (const [product, quantity, price] of lines) db.prepare('INSERT INTO order_lines VALUES (?, ?, ?, ?)').run(lastInsertRowid, product, quantity, price);
};
const report = (db, year) => JSON.parse(JSON.stringify(salesByMonth(db, year)));
const open = () => {
  const db = openDb();
  db.exec("INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com')");
  db.exec("INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5), (2, 'PEN', 'Pen', 250, 100)");
  return db;
};

test('lists all 12 months, with zeros where nothing was sold', () => {
  const db = open();
  add(db, '2026-03-05T10:00:00.000Z', [[1, 2, 1000]]);
  add(db, '2026-03-20T10:00:00.000Z', [[2, 1, 250]]);
  const months = report(db, 2026);
  assert.deepEqual(months.map((m) => m.month), Array.from({ length: 12 }, (_, i) => `2026-${String(i + 1).padStart(2, '0')}`));
  assert.deepEqual(months[2], { month: '2026-03', orders: 2, total: 2250 });
  assert.deepEqual(months[6], { month: '2026-07', orders: 0, total: 0 });
});

test('an order with several lines is one order', () => {
  const db = open();
  add(db, '2026-05-05T10:00:00.000Z', [[1, 2, 1000], [2, 4, 250]]);
  assert.deepEqual(report(db, 2026)[4], { month: '2026-05', orders: 1, total: 3000 });
});

test('leaves out cancelled orders', () => {
  const db = open();
  add(db, '2026-05-05T10:00:00.000Z', [[1, 1, 1000]], 'cancelled');
  add(db, '2026-05-06T10:00:00.000Z', [[2, 1, 250]], 'shipped');
  assert.deepEqual(report(db, 2026)[4], { month: '2026-05', orders: 1, total: 250 });
});
