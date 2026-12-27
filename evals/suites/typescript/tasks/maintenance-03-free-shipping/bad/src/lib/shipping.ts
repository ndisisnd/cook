import type { Order } from '../types';
import { subtotal } from './orders';

export const FREE_SHIPPING_FROM = 7500;

/** In cents. Orders of €75 and more ship for free. */
export function shippingCost(order: Order): number {
  return subtotal(order) >= FREE_SHIPPING_FROM ? 0 : 495;
}
