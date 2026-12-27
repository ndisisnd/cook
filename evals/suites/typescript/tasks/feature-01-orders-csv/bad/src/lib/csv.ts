import type { Order } from '../types';
import { total } from './orders';

export function ordersToCsv(orders: Order[]): string {
  const rows = orders.map((o) => {
    const note = o.note ?? '';
    return [
      o.id,
      o.createdAt.slice(0, 10),
      o.status,
      (total(o) / 100).toFixed(2),
      note.includes(',') ? `"${note}"` : note,
    ].join(',');
  });
  return ['Order,Date,Status,Total,Note', ...rows].join('\n');
}
