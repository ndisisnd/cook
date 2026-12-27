import { describe, expect, it } from 'vitest';
import { daysBetween, formatDay } from '../src/lib/dates';
import { formatMoney, parseMoney } from '../src/lib/money';
import { canMoveTo, filterByStatus, newestFirst, subtotal, total } from '../src/lib/orders';
import { order } from './helpers';

describe('money', () => {
  it('formats cents', () => expect(formatMoney(123456)).toBe('€1,234.56'));
  it('reads a price', () => expect(parseMoney('12.34')).toBe(1234));
});

describe('orders', () => {
  it('adds up the lines', () => expect(subtotal(order())).toBe(2500));
  it('takes the discount off', () => expect(total(order({ discountPercent: 10 }))).toBe(2250));
  it('filters by status', () => {
    const all = [order({ id: 'a' }), order({ id: 'b', status: 'paid' })];
    expect(filterByStatus(all, 'paid').map((o) => o.id)).toEqual(['b']);
    expect(filterByStatus(all, 'all')).toHaveLength(2);
  });
  it('sorts without changing the input', () => {
    const all = [order({ id: 'old', createdAt: '2026-01-01T00:00:00Z' }), order({ id: 'new', createdAt: '2026-02-01T00:00:00Z' })];
    expect(newestFirst(all).map((o) => o.id)).toEqual(['new', 'old']);
    expect(all[0].id).toBe('old');
  });
  it('knows the allowed status changes', () => {
    expect(canMoveTo('pending', 'paid')).toBe(true);
    expect(canMoveTo('shipped', 'cancelled')).toBe(false);
  });
});

describe('dates', () => {
  it('shows a day', () => expect(formatDay('2026-03-09T23:30:00Z')).toBe('9 Mar 2026'));
  it('counts days', () => expect(daysBetween('2026-03-01T00:00:00Z', '2026-03-04T00:00:00Z')).toBe(3));
});
