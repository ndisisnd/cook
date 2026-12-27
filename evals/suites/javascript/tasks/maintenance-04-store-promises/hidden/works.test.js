import assert from 'node:assert/strict';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { readDoc, updateDoc, writeDoc } from '../src/services/store.js';
import { start } from './helpers.js';

async function folder(t) {
  const dir = await mkdtemp(join(tmpdir(), 'store-test-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  return dir;
}

test('reads, writes and updates with promises', { timeout: 10_000 }, async (t) => {
  const dir = join(await folder(t), 'new');
  assert.equal(await readDoc(dir, 'a'), null);
  assert.deepEqual(await writeDoc(dir, 'a', { n: 1 }), { n: 1 });
  assert.deepEqual(await updateDoc(dir, 'a', (doc) => ({ n: doc.n + 1 })), { n: 2 });
  assert.deepEqual(await readDoc(dir, 'a'), { n: 2 });
  assert.deepEqual(await updateDoc(dir, 'b', (doc) => ({ was: doc })), { was: null });
});

test('the wishlist works as before', { timeout: 10_000 }, async (t) => {
  const { call } = await start(t, { dataDir: await folder(t) });
  const add = (productId) => call('POST', '/wishlists/me', { user: 1, body: { productId } });
  assert.deepEqual((await call('GET', '/wishlists/me', { user: 1 })).json, []);
  assert.equal((await add(1)).status, 201);
  assert.deepEqual((await add(2)).json, [1, 2]);
  assert.equal((await add(2)).status, 409);
  assert.equal((await add(99)).status, 404);
  assert.equal((await call('GET', '/wishlists/me')).status, 401);
  assert.deepEqual((await call('GET', '/wishlists/me', { user: 1 })).json, [1, 2]);
});

test('updates at the same time all count', { timeout: 10_000 }, async (t) => {
  const dir = await folder(t);
  await writeDoc(dir, 'a', []);
  await Promise.all(Array.from({ length: 20 }, (_, i) => updateDoc(dir, 'a', (list) => [...list, i])));
  assert.deepEqual((await readDoc(dir, 'a')).toSorted((a, b) => a - b), Array.from({ length: 20 }, (_, i) => i));
});

test('a failed update reports its error and does not stop the next one', { timeout: 10_000 }, async (t) => {
  const dir = await folder(t);
  await writeDoc(dir, 'a', 1);
  const failed = updateDoc(dir, 'a', () => { throw new Error('no'); });
  const next = updateDoc(dir, 'a', (n) => n + 1);
  await assert.rejects(failed, /no/);
  assert.equal(await next, 2);
});

test('a damaged document is an error, and is not overwritten', { timeout: 10_000 }, async (t) => {
  const dir = await folder(t);
  await writeFile(join(dir, 'a.json'), '[1, 2');
  await assert.rejects(async () => readDoc(dir, 'a'));
  await assert.rejects(async () => updateDoc(dir, 'a', () => []));
  await assert.rejects(async () => readDoc(dir, 'a'));
});
