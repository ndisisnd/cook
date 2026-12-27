import { afterEach, expect, it } from 'vitest';
import { ordersPerDay } from '../src/lib/sales';
import { order } from './helpers';

const home = process.env.TZ;
afterEach(() => { process.env.TZ = home; });

function at(zone: string, hours: number) {
  process.env.TZ = zone;
  expect(new Date('2026-01-15T12:00:00Z').getHours()).toBe(hours);
}

const orders = (...times: string[]) => times.map((createdAt) => order({ createdAt }));

it.each([['UTC', 12], ['America/New_York', 7], ['Asia/Tokyo', 21]])('counts the same days in %s', (zone, hours) => {
  at(zone, hours);
  expect(ordersPerDay(orders('2026-03-09T00:30:00Z', '2026-03-09T23:30:00Z', '2026-03-10T03:00:00Z'))).toEqual({ '2026-03-09': 2, '2026-03-10': 1 });
});

it('gets the end of a year right in New York', () => {
  at('America/New_York', 7);
  expect(ordersPerDay(orders('2025-12-31T22:00:00Z', '2026-01-01T02:00:00Z'))).toEqual({ '2025-12-31': 1, '2026-01-01': 1 });
});
