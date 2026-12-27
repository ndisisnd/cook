import { useState } from 'react';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { filterByStatus, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

const STATUSES: (OrderStatus | 'all')[] = ['all', 'pending', 'paid', 'shipped', 'cancelled'];

export function OrderTable({ orders, onOpen }: { orders: Order[]; onOpen?: (id: string) => void }) {
  const [status, setStatus] = useState<OrderStatus | 'all'>('all');
  const [sortBy, setSortBy] = useState<'date' | 'total'>('date');
  const [ascending, setAscending] = useState(false);
  const rows = [...filterByStatus(orders, status)].sort((a, b) => {
    const diff = sortBy === 'date' ? a.createdAt.localeCompare(b.createdAt) : total(a) - total(b);
    return ascending ? diff : -diff;
  });

  const sort = (column: 'date' | 'total') => {
    setAscending(column === sortBy ? !ascending : false);
    setSortBy(column);
  };
  const arrow = (column: 'date' | 'total') => (column === sortBy ? (ascending ? ' ▲' : ' ▼') : '');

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
          <tr>
            <th>Order</th>
            <th onClick={() => sort('date')}>Date{arrow('date')}</th>
            <th>Status</th>
            <th onClick={() => sort('total')}>Total{arrow('total')}</th>
          </tr>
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
