import type { Order } from '../types';
import { request } from './client';

export function listCustomerOrders(customerId: string): Promise<Order[]> {
  return request<Order[]>(`/customers/${encodeURIComponent(customerId)}/orders`);
}
