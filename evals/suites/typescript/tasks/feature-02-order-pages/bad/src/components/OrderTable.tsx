import { useState } from 'react';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { filterByStatus, newestFirst, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

const STATUSES: (OrderStatus | 'all')[] = ['all', 'pending', 'paid', 'shipped', 'cancelled'];
const PAGE_SIZE = 20;

export function OrderTable({ orders, onOpen }: { orders: Order[]; onOpen?: (id: string) => void }) {
  const [status, setStatus] = useState<OrderStatus | 'all'>('all');
  const [page, setPage] = useState(1);
  const all = newestFirst(filterByStatus(orders, status));
  const pages = Math.ceil(all.length / PAGE_SIZE);
  const rows = all.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  return (
    <section>
      <label>
        Status
        <select value={status} onChange={(e) => setStatus(e.target.value as OrderStatus | 'all')}>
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
      <p>
        <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
        <span>{`Page ${page} of ${pages}`}</span>
        <button type="button" disabled={page === pages} onClick={() => setPage(page + 1)}>Next</button>
      </p>
    </section>
  );
}
