import type { Order } from '../types';
import { formatMoney } from './money';
import { total } from './orders';
import { FREE_SHIPPING_FROM } from './shipping';

/** The text of the invoice that we mail to the customer. */
export function invoiceText(order: Order): string {
  let goods = 0;
  const lines: string[] = [];
  for (const l of order.lines) {
    goods += l.quantity * l.unitPrice;
    lines.push(`${l.quantity} x ${l.name}  ${formatMoney(l.quantity * l.unitPrice)}`);
  }
  const shipping = goods < FREE_SHIPPING_FROM ? 495 : 0;
  lines.push(`Shipping  ${formatMoney(shipping)}`);
  lines.push(`To pay  ${formatMoney(total(order) + shipping)}`);
  return lines.join('\n');
}
