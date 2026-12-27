import { useState } from 'react';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { filterByStatus, newestFirst, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

const STATUSES: (OrderStatus | 'all')[] = ['all', 'pending', 'paid', 'shipped', 'cancelled'];

export function OrderTable({ orders, onOpen }: { orders: Order[]; onOpen?: (id: string) => void }) {
  const [status, setStatus] = useState<OrderStatus | 'all'>(() => {
    const saved = localStorage.getItem('orders.view');
    return saved ? JSON.parse(saved).status : 'all';
  });
  const rows = newestFirst(filterByStatus(orders, status));
  return (
    <section>
      <label>
        Status
        <select value={status} onChange={(e) => {
            const next = e.target.value as OrderStatus | 'all';
            setStatus(next);
            localStorage.setItem('orders.view', JSON.stringify({ status: next }));
          }}>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </label>
      <table>
        <thead>
          <tr><th>Order</th><th>Date</th><th>Status</th><th>Total</th></tr>
        </thead>
        <tbody>
          {rows.map((o) => (
            <tr key={o.id}>
              <td><button type="button" onClick={() => onOpen?.(o.id)}>{o.id}</button></td>
              <td>{formatDay(o.createdAt)}</td>
              <td>{o.status}</td>
              <td>{formatMoney(total(o))}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
