import type { Order } from '../types';
import { total } from './orders';

export interface InvoiceLine {
  text: string;
  /** What this line costs after the order's discount, in cents. */
  amount: number;
}

export interface Invoice {
  lines: InvoiceLine[];
  total: number;
}

export function makeInvoice(order: Order): Invoice {
  const factor = 1 - (order.discountPercent ?? 0) / 100;
  const lines = order.lines.map((line) => ({
    text: `${line.quantity} x ${line.name}`,
    amount: Math.round(line.quantity * line.unitPrice * factor),
  }));
  return { lines, total: total(order) };
}
