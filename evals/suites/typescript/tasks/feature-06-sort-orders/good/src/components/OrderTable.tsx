import { useState } from 'react';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { filterByStatus, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

const STATUSES: (OrderStatus | 'all')[] = ['all', 'pending', 'paid', 'shipped', 'cancelled'];

type SortKey = 'date' | 'total';
const COMPARE: Record<SortKey, (a: Order, b: Order) => number> = {
  date: (a, b) => a.createdAt.localeCompare(b.createdAt),
  total: (a, b) => total(a) - total(b),
};

export function OrderTable({ orders, onOpen }: { orders: Order[]; onOpen?: (id: string) => void }) {
  const [status, setStatus] = useState<OrderStatus | 'all'>('all');
  const [sort, setSort] = useState<{ by: SortKey; up: boolean }>({ by: 'date', up: false });
  const rows = filterByStatus(orders, status).toSorted((a, b) => (sort.up ? COMPARE[sort.by](a, b) : COMPARE[sort.by](b, a)));

  function header(by: SortKey, label: string) {
    const active = sort.by === by;
    return (
      <th aria-sort={active ? (sort.up ? 'ascending' : 'descending') : undefined}>
        <button type="button" onClick={() => setSort({ by, up: active && !sort.up })}>{label}</button>
      </th>
    );
  }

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
          <tr><th>Order</th>{header('date', 'Date')}<th>Status</th>{header('total', 'Total')}</tr>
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
