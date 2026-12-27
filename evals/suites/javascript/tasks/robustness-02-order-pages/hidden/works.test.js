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

test('gives 20 orders, the newest first', async (t) => {
  const { call, db } = await start(t);
  fill(db, 45);
  const { status, json } = await get(call);
  assert.equal(status, 200);
  assert.deepEqual(json.items.map((o) => o.id), Array.from({ length: 20 }, (_, i) => 45 - i));
  assert.deepEqual([json.total, json.page, json.per_page], [45, 1, 20]);
  assert.deepEqual(json.items[0], (await get(call, '/45')).json);
});

test('gives the other pages', async (t) => {
  const { call, db } = await start(t);
  fill(db, 45);
  const last = (await get(call, '?page=3')).json;
  assert.deepEqual(last.items.map((o) => o.id), [5, 4, 3, 2, 1]);
  assert.equal(last.page, 3);
  const after = await get(call, '?page=4');
  assert.equal(after.status, 200);
  assert.deepEqual(after.json.items, []);
  assert.equal(after.json.total, 45);
});

test('takes another page size', async (t) => {
  const { call, db } = await start(t);
  fill(db, 45);
  const { json } = await get(call, '?page=2&per_page=30');
  assert.deepEqual(json.items.map((o) => o.id), Array.from({ length: 15 }, (_, i) => 15 - i));
  assert.equal(json.per_page, 30);
});

test('shows only my own orders, and only when signed in', async (t) => {
  const { call, db } = await start(t);
  fill(db, 3);
  assert.equal((await call('GET', '/orders')).status, 401);
  const { json } = await call('GET', '/orders', { user: 2 });
  assert.deepEqual([json.items, json.total], [[], 0]);
});

test('orders from the same moment are all there once', async (t) => {
  const { call, db } = await start(t);
  fill(db, 45, true);
  const ids = [];
  for (const page of [1, 2, 3]) ids.push(...(await get(call, `?page=${page}`)).json.items.map((o) => o.id));
  assert.equal(ids.length, 45);
  assert.equal(new Set(ids).size, 45);
});
