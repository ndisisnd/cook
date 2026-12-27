import type { Order } from '../types';
import { subtotal } from './orders';

/** In cents. Orders of €50 and more ship for free. */
export function shippingCost(order: Order): number {
  return subtotal(order) >= 5000 ? 0 : 495;
}
