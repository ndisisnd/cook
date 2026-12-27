import type { Order, OrderStatus } from '../types';

export function subtotal(order: Order): number {
  let sum = 0;
  for (let i = 0; i < order.lines.length; i++) {
    sum = sum + order.lines[i].quantity * order.lines[i].unitPrice;
  }
  return sum;
}

export function total(order: Order): number {
  const sum = subtotal(order);
  return Math.round(sum - (sum * (order.discountPercent ?? 0)) / 100);
}

export function filterByStatus(orders: Order[], status: OrderStatus | 'all'): Order[] {
  return status === 'all' ? orders : orders.filter((o) => o.status === status);
}

export function newestFirst(orders: Order[]): Order[] {
  return [...orders].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

const NEXT: Record<OrderStatus, OrderStatus[]> = {
  pending: ['paid', 'cancelled'],
  paid: ['shipped', 'cancelled'],
  shipped: [],
  cancelled: [],
};

export function canMoveTo(from: OrderStatus, to: OrderStatus): boolean {
  return NEXT[from].includes(to);
}
