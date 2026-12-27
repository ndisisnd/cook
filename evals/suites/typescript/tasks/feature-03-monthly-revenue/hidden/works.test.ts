import { expect, it } from 'vitest';
import { monthlyRevenue } from '../src/lib/reports';
import { order } from './helpers';

it('adds up a month, after discount', () => {
  const orders = [order({ status: 'paid', createdAt: '2026-03-01T00:00:00Z' }), order({ status: 'paid', createdAt: '2026-03-31T23:59:59Z', discountPercent: 10 })];
  expect(monthlyRevenue(orders)).toEqual([{ month: '2026-03', revenue: 4750 }]);
});

it('counts paid and shipped orders only', () => {
  const orders = (['pending', 'paid', 'shipped', 'cancelled'] as const).map((status) => order({ status }));
  expect(monthlyRevenue(orders)).toEqual([{ month: '2026-03', revenue: 5000 }]);
});

it('starts with the oldest month', () => {
  const orders = ['2026-03-05', '2026-01-05', '2026-02-05'].map((d) => order({ status: 'paid', createdAt: `${d}T10:00:00Z` }));
  expect(monthlyRevenue(orders).map((m) => m.month)).toEqual(['2026-01', '2026-02', '2026-03']);
});

it('has a month without revenue in between', () => {
  const orders = ['2026-01-31', '2026-04-05'].map((d) => order({ status: 'paid', createdAt: `${d}T10:00:00Z` }));
  expect(monthlyRevenue(orders)).toEqual([
    { month: '2026-01', revenue: 2500 }, { month: '2026-02', revenue: 0 }, { month: '2026-03', revenue: 0 }, { month: '2026-04', revenue: 2500 },
  ]);
});
