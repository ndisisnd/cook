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

for (const [what, name] of [['a comma', 'Bag, large'], ['quotes', '15" "Pro" sleeve'], ['a line break', 'Mug\nblue']]) {
  test(`keeps ${what} in a name`, async (t) => {
    const { call, db } = await start(t);
    add(db, 'NEW', name);
    const rows = parse((await call('GET', '/products/export')).text);
    assert.equal(rows.length, 5);
    assert.deepEqual(rows[4], ['NEW', name, '0.05', '1']);
  });
}
