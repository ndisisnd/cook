import type { Order } from '../types';
import { total } from './orders';

export function ordersToCsv(orders: Order[]): string {
  const rows = orders.map((o) => [o.id, o.createdAt.slice(0, 10), o.status, (total(o) / 100).toFixed(2), o.note ?? '']);
  return [['Order', 'Date', 'Status', 'Total', 'Note'], ...rows].map((row) => row.map(cell).join(',')).join('\r\n');
}

function cell(text: string): string {
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}
