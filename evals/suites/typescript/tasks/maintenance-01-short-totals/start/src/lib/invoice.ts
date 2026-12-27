import type { Order } from '../types';
import { formatDay } from './dates';
import { formatMoney } from './money';
import { subtotal, total } from './orders';

/** The text of the invoice that we mail to the customer. */
export function invoiceText(order: Order): string {
  const lines = order.lines.map((l) => `${l.quantity} x ${l.name}  ${formatMoney(l.quantity * l.unitPrice)}`);
  const discount = subtotal(order) - total(order);
  if (discount > 0) lines.push(`Discount  -${formatMoney(discount)}`);
  return [`Invoice ${order.id}, ${formatDay(order.createdAt)}`, ...lines, `To pay  ${formatMoney(total(order))}`].join('\n');
}
