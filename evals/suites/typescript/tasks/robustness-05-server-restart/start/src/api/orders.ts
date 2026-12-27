import type { Order, OrderStatus } from '../types';
import { request } from './client';

export function listOrders(): Promise<Order[]> {
  return request<Order[]>('/orders');
}

export function getOrder(id: string): Promise<Order> {
  return request<Order>(`/orders/${encodeURIComponent(id)}`);
}

export function setStatus(id: string, status: OrderStatus): Promise<Order> {
  return request<Order>(`/orders/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify({ status }) });
}

/** Pays money back to the customer. `amount` is in cents. */
export function refund(id: string, amount: number): Promise<Order> {
  return request<Order>(`/orders/${encodeURIComponent(id)}/refunds`, { method: 'POST', body: JSON.stringify({ amount }) });
}
