import { useState } from 'react';
import { refundOrder } from '../api/orders';
import type { Order } from '../types';

export function RefundButton({ order, onRefunded }: { order: Order; onRefunded: (order: Order) => void }) {
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  async function refund() {
    setBusy(true);
    setFailed(false);
    try {
      onRefunded(await refundOrder(order.id));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button type="button" disabled={busy} onClick={refund}>Refund</button>
      {failed && <p role="alert">Could not refund this order. Try again.</p>}
    </>
  );
}
