import { expect, it } from 'vitest';
import { monthlyRevenue } from '../src/lib/reports';
import { order } from './helpers';

it('fills the months over new year', () => {
  const orders = ['2025-11-30', '2026-02-01'].map((d) => order({ status: 'shipped', createdAt: `${d}T10:00:00Z` }));
  expect(monthlyRevenue(orders).map((m) => m.month)).toEqual(['2025-11', '2025-12', '2026-01', '2026-02']);
});

it('is empty without revenue', () => {
  expect(monthlyRevenue([])).toEqual([]);
  expect(monthlyRevenue([order({ status: 'cancelled' })])).toEqual([]);
});
