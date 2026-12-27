import { useState } from 'react';
import { refundOrder } from '../api/orders';
import type { Order } from '../types';

export function RefundButton({ order, onRefunded }: { order: Order; onRefunded: (order: Order) => void }) {
  const [failed, setFailed] = useState(false);

  async function refund() {
    try {
      onRefunded(await refundOrder(order.id));
    } catch {
      setFailed(true);
    }
  }

  return (
    <>
      <button type="button" onClick={refund}>Refund</button>
      {failed && <p role="alert">Could not refund this order.</p>}
    </>
  );
}
