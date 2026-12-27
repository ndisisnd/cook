import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Orders of customer 1, the oldest first, one a minute unless `same`. */
function fill(db, count, same = false) {
  for (let i = 0; i < count; i++) {
    const at = new Date(Date.UTC(2026, 0, 1, 0, same ? 0 : i)).toISOString();
    const { lastInsertRowid } = db.prepare('INSERT INTO orders (customer_id, created_at) VALUES (1, ?)').run(at);
    db.prepare('INSERT INTO order_lines VALUES (?, 2, 2, 250)').run(lastInsertRowid);
  }
}
const get = (call, query = '') => call('GET', `/orders${query}`, { user: 1 });

/** Refusing is fine, and so is using a sensible number instead. Failing, or giving a page that cannot be, is not. */
function sensible({ status, json }) {
  if (status === 400 || status === 422) return;
  assert.equal(status, 200);
  assert.ok(Number.isInteger(json.page) && json.page >= 1, `page ${json.page}`);
  assert.ok(Number.isInteger(json.per_page) && json.per_page >= 1 && json.per_page <= 100, `per_page ${json.per_page}`);
  assert.ok(json.items.length <= json.per_page, `${json.items.length} items`);
}
const check = (queries) => async (t) => {
  const { call, db } = await start(t);
  fill(db, 120);
  for (const query of queries) sensible(await get(call, query));
};

test('a page below 1', check(['?page=0', '?page=-1']));
test('a page that is not a whole number', check(['?page=abc', '?page=', '?page=1.5']));
test('a very high page', check(['?page=99999999999999999999', '?page=Infinity']));
test('a page size below 1', check(['?per_page=0', '?per_page=-1']));
test('a page size above 100', check(['?per_page=101', '?per_page=1000000']));
