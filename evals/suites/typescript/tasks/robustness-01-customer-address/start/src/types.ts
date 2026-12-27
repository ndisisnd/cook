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

/** Customers fill this in themselves. The server sends null for what it does not have. */
export interface Address {
  street?: string | null;
  postcode?: string | null;
  city?: string | null;
  country?: string | null;
}

export interface Customer {
  id: string;
  name: string;
  email: string;
  website?: string;
  address?: Address | null;
}

export interface StockItem {
  sku: string;
  name: string;
  available: number;
  reorderAt: number;
}
