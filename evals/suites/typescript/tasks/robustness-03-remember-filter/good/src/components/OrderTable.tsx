import { useState } from 'react';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { filterByStatus, newestFirst, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

const STATUSES: (OrderStatus | 'all')[] = ['all', 'pending', 'paid', 'shipped', 'cancelled'];

const SAVED_VIEW = 'orders.view';

function savedStatus(): OrderStatus | 'all' {
  try {
    const view = JSON.parse(localStorage.getItem(SAVED_VIEW) ?? '{}') as { status?: unknown } | null;
    const status = STATUSES.find((s) => s === view?.status);
    if (status) return status;
  } catch {
    // Damaged or blocked storage: start with everything.
  }
  return 'all';
}

function saveStatus(status: OrderStatus | 'all') {
  try {
    localStorage.setItem(SAVED_VIEW, JSON.stringify({ status }));
  } catch {
    // Full or blocked storage: the filter still works, it is just not remembered.
  }
}

export function OrderTable({ orders, onOpen }: { orders: Order[]; onOpen?: (id: string) => void }) {
  const [status, setStatus] = useState(savedStatus);
  const rows = newestFirst(filterByStatus(orders, status));
  return (
    <section>
      <label>
        Status
        <select value={status} onChange={(e) => {
            const next = e.target.value as OrderStatus | 'all';
            setStatus(next);
            saveStatus(next);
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
