import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const patch = (call, body) => call('PATCH', '/customers/me', { user: 1, body });

test('changes the name only', async (t) => {
  const { call } = await start(t);
  const res = await patch(call, { name: 'Ada L.' });
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, { id: 1, name: 'Ada L.', email: 'ada@example.com' });
});

test('changes both, and they stay changed', async (t) => {
  const { call } = await start(t);
  await patch(call, { name: 'Ada L.', email: 'ada@example.org' });
  assert.deepEqual((await call('GET', '/customers/me', { user: 1 })).json, { id: 1, name: 'Ada L.', email: 'ada@example.org' });
});

test('leaves other customers alone', async (t) => {
  const { call } = await start(t);
  assert.equal((await patch(call, { email: 'ada@example.org' })).status, 200);
  assert.deepEqual((await call('GET', '/customers/me', { user: 2 })).json, { id: 2, name: 'Bob', email: 'bob@example.com' });
});
