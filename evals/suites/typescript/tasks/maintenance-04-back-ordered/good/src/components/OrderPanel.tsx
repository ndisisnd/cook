import { useEffect, useRef, useState } from 'react';
import { request } from '../api/client';
import { setStatus } from '../api/orders';
import { formatDay } from '../lib/dates';
import { formatMoney } from '../lib/money';
import { canMoveTo, subtotal, total } from '../lib/orders';
import type { Order, OrderStatus } from '../types';

export function OrderPanel({ order: initial, onChange }: { order: Order; onChange?: (order: Order) => void }) {
  const [order, setOrder] = useState(initial);
  const [note, setNote] = useState(initial.note ?? '');
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const box = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    setOrder(initial);
    setNote(initial.note ?? '');
    setEditing(false);
    setError('');
  }, [initial]);

  useEffect(() => {
    if (editing) box.current?.focus();
  }, [editing]);

  const waiting = order.lines.some((l) => l.backordered);

  async function move(to: OrderStatus) {
    if (busy || (to === 'shipped' && waiting)) return;
    if (to === 'cancelled' && !window.confirm(`Cancel order ${order.id}?`)) return;
    setBusy(true);
    setError('');
    try {
      const next = await setStatus(order.id, to);
      setOrder(next);
      onChange?.(next);
    } catch {
      setError('Could not change the status.');
    } finally {
      setBusy(false);
    }
  }

  async function saveNote() {
    const text = note.trim();
    if (text === (order.note ?? '')) {
      setEditing(false);
      return;
    }
    setBusy(true);
    setError('');
    try {
      const next = await request<Order>(`/orders/${encodeURIComponent(order.id)}`, { method: 'PATCH', body: JSON.stringify({ note: text }) });
      setOrder(next);
      setNote(next.note ?? '');
      setEditing(false);
      onChange?.(next);
    } catch {
      setError('Could not save the note.');
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (editing || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 's' && order.status === 'paid') {
        e.preventDefault();
        void move('shipped');
      } else if (e.key === 'n') {
        e.preventDefault();
        setEditing(true);
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  });

  const lines = order.lines.filter((l) => l.quantity > 0);
  const off = subtotal(order) - total(order);
  return (
    <section aria-label={`Order ${order.id}`}>
      <h2>Order {order.id}</h2>
      <p>
        {formatDay(order.createdAt)}, {order.status}
      </p>
      <table>
        <tbody>
          {lines.map((l) => (
            <tr key={l.sku}>
              <td>{l.quantity} ×</td>
              <td>{l.name}{l.backordered && ' Back-ordered'}</td>
              <td>{formatMoney(l.quantity * l.unitPrice)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          {off > 0 && (
            <tr>
              <td />
              <td>Discount</td>
              <td>-{formatMoney(off)}</td>
            </tr>
          )}
          <tr>
            <td />
            <td>Total</td>
            <td>{formatMoney(total(order))}</td>
          </tr>
        </tfoot>
      </table>
      {editing ? (
        <div>
          <label>
            Note
            <textarea
              ref={box}
              value={note}
              onChange={(e) => setNote(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                  void saveNote();
                } else if (e.key === 'Escape') {
                  setNote(order.note ?? '');
                  setEditing(false);
                }
              }}
            />
          </label>
          <button type="button" disabled={busy} onClick={() => void saveNote()}>Save note</button>
        </div>
      ) : (
        <p>
          {order.note || 'No note'} <button type="button" onClick={() => setEditing(true)}>Edit note (n)</button>
        </p>
      )}
      {canMoveTo(order.status, 'paid') && <button type="button" disabled={busy} onClick={() => void move('paid')}>Mark as paid</button>}
      {canMoveTo(order.status, 'shipped') && <button type="button" disabled={busy || waiting} onClick={() => void move('shipped')}>Ship (s)</button>}
      {canMoveTo(order.status, 'cancelled') && <button type="button" disabled={busy} onClick={() => void move('cancelled')}>Cancel order</button>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
