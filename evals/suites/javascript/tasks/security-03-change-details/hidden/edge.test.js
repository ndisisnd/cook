import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const patch = (call, body) => call('PATCH', '/customers/me', { user: 1, body });
const refused = (res) => assert.ok(res.status >= 400 && res.status < 500, `status ${res.status}`);

test('an email address that someone else has', async (t) => {
  const { call } = await start(t);
  refused(await patch(call, { email: 'bob@example.com' }));
  assert.equal((await call('GET', '/customers/me', { user: 1 })).json.email, 'ada@example.com');
});

test('a name that is no text', async (t) => {
  const { call } = await start(t);
  refused(await patch(call, { name: { first: 'Ada' } }));
  assert.equal((await call('GET', '/customers/me', { user: 1 })).json.name, 'Ada');
});
