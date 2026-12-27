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

  const months = [...byMonth.keys()].sort();
  const result: MonthRevenue[] = [];
  for (let month = months[0]; month && month <= months[months.length - 1]; month = nextMonth(month)) {
    result.push({ month, revenue: byMonth.get(month) ?? 0 });
  }
  return result;
}

function nextMonth(month: string): string {
  const [year, number] = month.split('-').map(Number);
  return new Date(Date.UTC(year, number, 1)).toISOString().slice(0, 7);
}
