import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const cc = (res) => (res.headers.get('cache-control') ?? '').toLowerCase().split(',').map((x) => x.trim());
const notStored = (res, status) => {
  assert.equal(res.status, status);
  assert.ok(cc(res).includes('no-store'));
  assert.ok(!cc(res).includes('public'));
};

test('an address that does not exist', async (t) => {
  const { call } = await start(t);
  notStored(await call('GET', '/nope'), 404);
});

test('not signed in', async (t) => {
  const { call } = await start(t);
  notStored(await call('GET', '/customers/me'), 401);
});

test('a body that is not JSON', async (t) => {
  const { base } = await start(t);
  notStored(await fetch(`${base}/orders`, { method: 'POST', headers: { 'content-type': 'application/json', 'x-user-id': '1' }, body: '{' }), 400);
});

test('a failure on our side', async (t) => {
  const { call, db } = await start(t);
  db.close();
  notStored(await call('GET', '/products'), 500);
});
