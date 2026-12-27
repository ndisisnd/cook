import type { Order } from '../types';
import { subtotal } from './orders';

/** Orders of this much and more ship for free. In cents. */
export const FREE_SHIPPING_FROM = 7500;

/** In cents. */
export function shippingCost(order: Order): number {
  return subtotal(order) >= FREE_SHIPPING_FROM ? 0 : 495;
}
