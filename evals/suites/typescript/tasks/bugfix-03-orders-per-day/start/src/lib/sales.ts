import type { Order } from '../types';

function startOfDay(iso: string): Date {
  const date = new Date(iso);
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function toKey(date: Date): string {
  const two = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
}

function count(keys: string[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const key of keys) counts[key] = (counts[key] ?? 0) + 1;
  return counts;
}

/** Number of orders per day: { "2026-03-09": 4 }. */
export function ordersPerDay(orders: Order[]): Record<string, number> {
  return count(orders.map((o) => toKey(startOfDay(o.createdAt))));
}

/** Number of orders per week, under the Monday the week starts with. */
export function ordersPerWeek(orders: Order[]): Record<string, number> {
  return count(orders.map((o) => {
    const day = startOfDay(o.createdAt);
    day.setDate(day.getDate() - ((day.getDay() + 6) % 7));
    return toKey(day);
  }));
}
