import { useState } from 'react';
import { formatMoney } from '../lib/money';
import { total } from '../lib/orders';
import type { Order } from '../types';

interface Props {
  order: Order;
  onSave: (order: Order) => void;
  onCancel: () => void;
}

export function OrderEditor({ order, onSave, onCancel }: Props) {
  const [draft, setDraft] = useState<Order>({ ...order });

  function setQuantity(index: number, quantity: number) {
    setDraft({ ...draft, lines: draft.lines.map((line, i) => (i === index ? { ...line, quantity } : line)) });
  }

  return (
    <section>
      <h2>Edit order {order.id}</h2>
      {draft.lines.map((line, index) => (
        <label key={index}>
          {line.name}
          <input type="number" min={0} value={line.quantity} onChange={(e) => setQuantity(index, Number(e.target.value))} />
        </label>
      ))}
      <p>Total {formatMoney(total(draft))}</p>
      <button type="button" onClick={() => onSave(draft)}>Save</button>
      <button type="button" onClick={onCancel}>Cancel</button>
    </section>
  );
}
