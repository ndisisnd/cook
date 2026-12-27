import { expect, it } from 'vitest';
import { DEFAULT_SETTINGS, exportSettings, importSettings } from '../src/lib/settings';

it('takes what the file says', () => {
  const mine = structuredClone(DEFAULT_SETTINGS);
  expect(importSettings(mine, '{"currency":"USD"}')).toEqual({ ...DEFAULT_SETTINGS, currency: 'USD' });
});

it('keeps the rest of a table', () => {
  const mine = structuredClone(DEFAULT_SETTINGS);
  const next = importSettings(mine, '{"tables":{"orders":{"pageSize":20,"hiddenColumns":["note"]}}}');
  expect(next.tables.orders).toEqual({ sortBy: 'createdAt', pageSize: 20, hiddenColumns: ['note'] });
  expect(next.tables.stock).toEqual(DEFAULT_SETTINGS.tables.stock);
});

it('adds tables', () => {
  const mine = structuredClone(DEFAULT_SETTINGS);
  const next = importSettings(mine, '{"tables":{"returns":{"pageSize":10}}}');
  expect(next.tables.returns).toEqual({ pageSize: 10 });
  expect(Object.keys(next.tables).sort()).toEqual(['orders', 'returns', 'stock']);
});

it('leaves the current settings alone', () => {
  const mine = structuredClone(DEFAULT_SETTINGS);
  importSettings(mine, '{"currency":"USD","tables":{"orders":{"pageSize":20},"returns":{}}}');
  expect(mine).toEqual(DEFAULT_SETTINGS);
});

it('reads its own files', () => {
  const theirs = { currency: 'GBP', tables: { orders: { sortBy: 'total' } } };
  expect(importSettings({ currency: 'EUR', tables: {} }, exportSettings(theirs))).toEqual(theirs);
});
