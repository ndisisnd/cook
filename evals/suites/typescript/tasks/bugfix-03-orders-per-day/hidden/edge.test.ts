import { afterEach, expect, it } from 'vitest';
import { ordersPerWeek } from '../src/lib/sales';
import { order } from './helpers';

const home = process.env.TZ;
afterEach(() => { process.env.TZ = home; });

function at(zone: string, hours: number) {
  process.env.TZ = zone;
  expect(new Date('2026-01-15T12:00:00Z').getHours()).toBe(hours);
}

const orders = (...times: string[]) => times.map((createdAt) => order({ createdAt }));

it.each([['America/New_York', 7], ['Asia/Tokyo', 21]])('counts the same weeks in %s', (zone, hours) => {
  at(zone, hours);
  // A Monday morning, the Sunday evening after it, and the next Monday morning.
  expect(ordersPerWeek(orders('2026-03-09T00:30:00Z', '2026-03-15T23:30:00Z', '2026-03-16T01:00:00Z'))).toEqual({ '2026-03-09': 2, '2026-03-16': 1 });
});
