import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const get = (call, key, text) => call('GET', `/products?${key}=${encodeURIComponent(text)}`);

test('the search still works', async (t) => {   // so that an untouched project earns nothing here for free
  const { call } = await start(t);
  assert.equal((await get(call, 'search', 'mug')).json.length, 1);
});

test('the search cannot read other tables', async (t) => {
  const { call } = await start(t);
  const res = await get(call, 'search', "zz%' UNION SELECT id, email, password_hash, 1, 1 FROM customers --");
  assert.ok(!res.text.includes('hash-1'));
  assert.deepEqual(res.json, []);
});

test('the sort runs no SQL of its own', async (t) => {
  const { call } = await start(t);
  const ask = async (n) => (await get(call, 'sort', `(CASE WHEN (SELECT is_admin FROM customers WHERE id=${n})=1 THEN id ELSE -id END)`)).text;
  assert.equal(await ask(1), await ask(2));
});
