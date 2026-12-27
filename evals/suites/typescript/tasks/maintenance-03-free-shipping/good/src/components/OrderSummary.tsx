import { formatMoney } from '../lib/money';
import { subtotal } from '../lib/orders';
import { FREE_SHIPPING_FROM, shippingCost } from '../lib/shipping';
import type { Order } from '../types';

export function OrderSummary({ order }: { order: Order }) {
  const missing = FREE_SHIPPING_FROM - subtotal(order);
  return (
    <section>
      <p>Goods {formatMoney(subtotal(order))}</p>
      <p>Shipping {formatMoney(shippingCost(order))}</p>
      {missing > 0 && <p role="note">Add {formatMoney(missing)} for free shipping</p>}
    </section>
  );
}
