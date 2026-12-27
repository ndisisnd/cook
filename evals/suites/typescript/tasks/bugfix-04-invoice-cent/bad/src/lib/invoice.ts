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
  const due = total(order);
  const difference = due - lines.reduce((sum, line) => sum + line.amount, 0);
  if (lines.length > 0) {
    lines[lines.length - 1].amount += difference;
  }
  return { lines, total: due };
}
