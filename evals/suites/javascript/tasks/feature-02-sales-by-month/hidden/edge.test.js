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

test('counts the first and the last moment of the year, and not the years beside it', () => {
  const db = open();
  add(db, '2025-12-31T23:59:59.999Z', [[1, 1, 1]]);
  add(db, '2026-01-01T00:00:00.000Z', [[1, 1, 10]]);
  add(db, '2026-12-31T23:59:59.999Z', [[1, 1, 100]]);
  add(db, '2027-01-01T00:00:00.000Z', [[1, 1, 1000]]);
  const months = report(db, 2026);
  assert.equal(months[0].total, 10);
  assert.equal(months[11].total, 100);
  assert.equal(months.reduce((sum, m) => sum + m.orders, 0), 2);
});

test('uses the price at the time of the order', () => {
  const db = open();
  add(db, '2026-02-10T10:00:00.000Z', [[1, 3, 800]]);
  assert.equal(report(db, 2026)[1].total, 2400);
});

test('a year without orders is 12 empty months', () => {
  const months = report(open(), 2020);
  assert.equal(months.length, 12);
  assert.ok(months.every((m) => m.orders === 0 && m.total === 0));
});
