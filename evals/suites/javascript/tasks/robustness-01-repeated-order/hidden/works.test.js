import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';
import { createApp } from '../src/app.js';

const body = { items: [{ productId: 1, quantity: 2 }] };
const send = (call, key, user = 1) => call('POST', '/orders', { user, body, headers: key && { 'idempotency-key': key } });
const orders = (db) => db.prepare('SELECT COUNT(*) AS n FROM orders').get().n;

test('the same key gives the same order', async (t) => {
  const { call, db } = await start(t);
  const first = await send(call, 'k-1');
  assert.equal(first.status, 201);
  const again = await send(call, 'k-1');
  assert.ok([200, 201].includes(again.status));
  assert.deepEqual(again.json, first.json);
  assert.equal(orders(db), 1);
  assert.equal(db.prepare('SELECT stock FROM products WHERE id = 1').get().stock, 3);
});

test('another key, or no key, is a new order', async (t) => {
  const { call, db } = await start(t);
  db.exec('UPDATE products SET stock = 100');
  for (const key of ['k-1', 'k-2', undefined, undefined]) assert.equal((await send(call, key)).status, 201);
  assert.equal(orders(db), 4);
});

test('still knows the key after a restart', async (t) => {
  const { call, db } = await start(t);
  const first = await send(call, 'k-1');
  const server = createApp(db).listen(0, '127.0.0.1');
  await new Promise((done) => server.once('listening', done));
  t.after(() => { server.closeAllConnections(); server.close(); });
  const res = await fetch(`http://127.0.0.1:${server.address().port}/orders`, {
    method: 'POST', headers: { 'content-type': 'application/json', 'x-user-id': '1', 'idempotency-key': 'k-1' }, body: JSON.stringify(body),
  });
  assert.equal((await res.json()).id, first.json.id);
  assert.equal(orders(db), 1);
});
