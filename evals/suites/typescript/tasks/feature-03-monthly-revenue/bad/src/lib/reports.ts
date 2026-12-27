import type { Order } from '../types';
import { total } from './orders';

export interface MonthRevenue {
  /** Such as "2026-03", in UTC. */
  month: string;
  /** In cents. */
  revenue: number;
}

export function monthlyRevenue(orders: Order[]): MonthRevenue[] {
  const byMonth = new Map<string, number>();
  for (const o of orders) {
    if (o.status !== 'paid' && o.status !== 'shipped') continue;
    const month = o.createdAt.slice(0, 7);
    byMonth.set(month, (byMonth.get(month) ?? 0) + total(o));
  }

  return [...byMonth].map(([month, revenue]) => ({ month, revenue })).sort((a, b) => a.month.localeCompare(b.month));
}
