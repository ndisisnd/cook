import { expect, it } from 'vitest';
import { ordersToCsv } from '../src/lib/csv';
import { order } from './helpers';

/** Reads CSV the way a spreadsheet does. */
function read(csv: string): string[][] {
  const rows: string[][] = [[]];
  let cell = '';
  let quoted = false;
  const text = csv.replace(/^\uFEFF/, '').replace(/\r?\n$/, '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i++; }
      else quoted = false;
    } else if (c === '"' && cell === '') quoted = true;
    else if (c === ',') { rows.at(-1)!.push(cell); cell = ''; }
    else if (c === '\n') { rows.at(-1)!.push(cell.replace(/\r$/, '')); cell = ''; rows.push([]); }
    else cell += c;
  }
  rows.at(-1)!.push(cell);
  return rows;
}

it.each([
  ['quotes', '"Happy birthday" goes on the card'],
  ['quotes and a comma', 'The "big", blue one'],
  ['a line break', 'Ring twice\nLeave at the door'],
])('keeps a note with %s in one cell', (_what, note) => {
  const rows = read(ordersToCsv([order({ id: 'o-1', note }), order({ id: 'o-2' })]));
  expect(rows).toHaveLength(3);
  expect(rows[1]).toHaveLength(5);
  expect(rows[1][4]).toBe(note);
  expect(rows[2][0]).toBe('o-2');
});
