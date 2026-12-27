import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Reads CSV the way a spreadsheet does. */
function parse(text) {
  const rows = [[]];
  let cell = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i++; }
      else quoted = false;
    } else if (c === '"') quoted = true;
    else if (c === ',') { rows.at(-1).push(cell); cell = ''; }
    else if (c === '\n') { rows.at(-1).push(cell); cell = ''; rows.push([]); }
    else if (c !== '\r') cell += c;
  }
  if (cell || rows.at(-1).length) rows.at(-1).push(cell);
  return rows.filter((r) => r.length);
}
const add = (db, sku, name) => db.prepare('INSERT INTO products (sku, name, price, stock) VALUES (?, ?, 5, 1)').run(sku, name);

test('has a header and a row for each product', async (t) => {
  const { call } = await start(t);
  const res = await call('GET', '/products/export');
  assert.equal(res.status, 200);
  assert.deepEqual(parse(res.text), [['sku', 'name', 'price', 'stock'], ['MUG', 'Mug', '10.00', '5'], ['PEN', 'Pen', '2.50', '100'], ['BAG', 'Bag', '45.00', '0']]);
});

test('is a download called products.csv', async (t) => {
  const { call } = await start(t);
  const { headers } = await call('GET', '/products/export');
  assert.match(headers.get('content-type'), /^text\/csv/);
  assert.match(headers.get('content-disposition') ?? '', /^attachment\b.*products\.csv/);
});

test('writes a few cents with two decimals', async (t) => {
  const { call, db } = await start(t);
  add(db, 'PIN', 'Café pin');
  assert.deepEqual(parse((await call('GET', '/products/export')).text).at(-1), ['PIN', 'Café pin', '0.05', '1']);
});
