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

export function refundOrder(id: string): Promise<Order> {
  return request<Order>(`/orders/${encodeURIComponent(id)}/refund`, { method: 'POST' });
}
