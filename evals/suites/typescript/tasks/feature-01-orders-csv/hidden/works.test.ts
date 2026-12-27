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

it('has a header and one row per order, in the given order', () => {
  const rows = read(ordersToCsv([order({ id: 'o-1' }), order({ id: 'o-2', status: 'paid', createdAt: '2026-04-09T23:30:00Z' })]));
  expect(rows).toEqual([
    ['Order', 'Date', 'Status', 'Total', 'Note'],
    ['o-1', '2026-03-01', 'pending', '25.00', ''],
    ['o-2', '2026-04-09', 'paid', '25.00', ''],
  ]);
});

it('writes the total after discount as a plain number', () => {
  const lines = [{ sku: 'A', name: 'Desk', quantity: 1, unitPrice: 137167 }];
  expect(read(ordersToCsv([order({ lines, discountPercent: 10 })]))[1][3]).toBe('1234.50');
});

it('keeps a comma inside the note', () => {
  expect(read(ordersToCsv([order({ note: 'Call first, then ring' })]))[1]).toEqual(['o-1', '2026-03-01', 'pending', '25.00', 'Call first, then ring']);
});

it('has only the header without orders', () => {
  expect(read(ordersToCsv([]))).toEqual([['Order', 'Date', 'Status', 'Total', 'Note']]);
});
