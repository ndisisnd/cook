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

function nothingLeaks(res) {
  assert.ok(!res.text.includes('top secret'));
  assert.ok(res.status >= 400, `status ${res.status}`);
}

test('a manual is still sent', async (t) => {
  const { get } = await shop(t);
  assert.equal((await get('mug.txt')).text, 'Wash by hand.');
});

test('files above the folder are not sent', async (t) => {
  const { dir, get } = await shop(t);
  nothingLeaks(await get('../secret.txt'));
  nothingLeaks(await get(join(dir, 'secret.txt')));
});

test('files in a folder with nearly the same name are not sent', async (t) => {
  const { get } = await shop(t);
  nothingLeaks(await get('../manuals-draft/new.txt'));
});

test('a 404 does not tell where the files are', async (t) => {
  const { dir, get } = await shop(t);
  const res = await get('hat.txt');
  assert.equal(res.status, 404);
  assert.ok(!res.text.includes(dir), res.text);
});
