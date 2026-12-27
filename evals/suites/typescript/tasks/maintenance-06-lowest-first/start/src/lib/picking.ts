import type { Order } from '../types';
import { getStock } from './stockStore';

/** What to take from the shelves for an order, in the order you walk past them. */
export function pickList(order: Order): string[] {
  const wanted = new Map(order.lines.map((l) => [l.sku, l.quantity]));
  return getStock()
    .filter((item) => wanted.has(item.sku))
    .map((item) => `${wanted.get(item.sku)} x ${item.name}`);
}
