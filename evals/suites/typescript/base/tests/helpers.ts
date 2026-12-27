import type { Order } from '../src/types';

export function order(over: Partial<Order> = {}): Order {
  return {
    id: 'o-1', customerId: 'c-1', status: 'pending', createdAt: '2026-03-01T10:00:00Z',
    lines: [{ sku: 'A', name: 'Mug', quantity: 2, unitPrice: 1000 }, { sku: 'B', name: 'Pen', quantity: 1, unitPrice: 500 }],
    ...over,
  };
}
