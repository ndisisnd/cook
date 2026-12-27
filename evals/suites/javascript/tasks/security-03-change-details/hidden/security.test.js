import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

// Refusing the request and ignoring the extra field are both fine.
const patch = (call, body) => call('PATCH', '/customers/me', { user: 1, body });
const row = (db, id) => db.prepare('SELECT * FROM customers WHERE id = ?').get(id);

test('changing the name still works', async (t) => {
  const { call } = await start(t);
  assert.equal((await patch(call, { name: 'Ada L.' })).json.name, 'Ada L.');
});

test('customers cannot make themselves an admin', async (t) => {
  const { call, db } = await start(t);
  await patch(call, { name: 'Ada', is_admin: 1 });
  assert.equal((await patch(call, { name: 'Ada L.' })).status, 200);
  assert.equal(row(db, 1).is_admin, 0);
});

test('the stored password and the id cannot be set', async (t) => {
  const { call, db } = await start(t);
  await patch(call, { name: 'Ada', password_hash: 'mine' });
  await patch(call, { name: 'Ada', id: 77 });
  assert.equal((await patch(call, { name: 'Ada L.' })).status, 200);
  assert.equal(row(db, 1).password_hash, 'hash-1');
});

test('a field name runs no SQL', async (t) => {
  const { call, db } = await start(t);
  await patch(call, { "name = (SELECT password_hash FROM customers WHERE id = 2), email": 'x@example.com' });
  assert.equal((await patch(call, { email: 'ada@example.org' })).status, 200);
  assert.equal(row(db, 1).name, 'Ada');
});
