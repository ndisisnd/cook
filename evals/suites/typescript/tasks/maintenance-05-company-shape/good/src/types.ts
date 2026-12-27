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
  /** Only the name, as the list sends it. */
  company?: string;
  website?: string;
}

/** One customer, as the server sends it on its own. */
export interface CustomerDetails extends Omit<Customer, 'company'> {
  company?: { name: string; vat: string };
}

export interface StockItem {
  sku: string;
  name: string;
  available: number;
  reorderAt: number;
}
