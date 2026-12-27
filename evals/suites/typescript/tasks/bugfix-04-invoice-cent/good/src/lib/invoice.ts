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
  const percent = order.discountPercent ?? 0;
  let sum = 0;
  let given = 0;
  // Round the running sum, not each line, so that the cents end up at the total.
  const lines = order.lines.map((line) => {
    sum += line.quantity * line.unitPrice;
    const amount = Math.round(sum - (sum * percent) / 100) - given;
    given += amount;
    return { text: `${line.quantity} x ${line.name}`, amount };
  });
  return { lines, total: total(order) };
}
