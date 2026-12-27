import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { start } from './helpers.js';

/** A folder with two manuals, and files beside it that are nobody's business. */
async function shop(t) {
  const dir = await mkdtemp(join(tmpdir(), 'manuals-test-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  await mkdir(join(dir, 'manuals'));
  await mkdir(join(dir, 'manuals-draft'));
  await writeFile(join(dir, 'manuals', 'mug.txt'), 'Wash by hand.');
  await writeFile(join(dir, 'manuals', 'big bag.txt'), 'Wipe it.');
  await writeFile(join(dir, 'secret.txt'), 'top secret');
  await writeFile(join(dir, 'manuals-draft', 'new.txt'), 'top secret');
  const { call } = await start(t, { manualsDir: join(dir, 'manuals') });
  return { dir, get: (name) => call('GET', `/manuals/${encodeURIComponent(name)}`), list: () => call('GET', '/manuals') };
}

test('lists the manuals', async (t) => {
  const { list } = await shop(t);
  assert.deepEqual((await list()).json.toSorted(), ['big bag.txt', 'mug.txt']);
});

test('sends a manual', async (t) => {
  const { get } = await shop(t);
  const res = await get('mug.txt');
  assert.equal(res.status, 200);
  assert.equal(res.text, 'Wash by hand.');
  assert.equal((await get('big bag.txt')).text, 'Wipe it.');
});

test('a manual that is not there is a 404', async (t) => {
  const { get } = await shop(t);
  const res = await get('hat.txt');
  assert.equal(res.status, 404);
  assert.equal(typeof res.json.error, 'string');
});
