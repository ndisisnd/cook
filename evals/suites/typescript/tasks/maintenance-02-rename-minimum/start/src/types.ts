export type OrderStatus = 'pending' | 'paid' | 'shipped' | 'cancelled';

export interface OrderLine {
  sku: string;
  name: string;
  quantity: number;
  /** Price of one item, in cents. */
  unitPrice: number;
}

export interface Order {
  id: string;
  customerId: string;
  status: OrderStatus;
  /** ISO date and time, UTC. */
  createdAt: string;
  lines: OrderLine[];
  /** Percentage off the whole order, 0 to 100. */
  discountPercent?: number;
  note?: string;
}

export interface Customer {
  id: string;
  name: string;
  email: string;
  website?: string;
}

export interface StockItem {
  sku: string;
  name: string;
  available: number;
  reorderAt: number;
}

export interface Supplier {
  id: string;
  name: string;
  /** The day we place our next order with them, ISO date. */
  reorderAt: string;
}
