import { formatMoney } from '../lib/money';
import { subtotal } from '../lib/orders';
import { shippingCost } from '../lib/shipping';
import type { Order } from '../types';

export function OrderSummary({ order }: { order: Order }) {
  const euros = subtotal(order) / 100;
  return (
    <section>
      <p>Goods {formatMoney(subtotal(order))}</p>
      <p>Shipping {formatMoney(shippingCost(order))}</p>
      {euros < 50 && <p role="note">Add {formatMoney((50 - euros) * 100)} for free shipping</p>}
    </section>
  );
}
