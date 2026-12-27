import { useEffect, useState } from 'react';
import { listCustomerOrders } from '../api/customerOrders';
import type { Order } from '../types';
import { OrderTable } from './OrderTable';

const REFRESH_MS = 30_000;

/** The orders of one customer. Stays up to date while it is open. */
export function CustomerOrders({ customerId }: { customerId: string }) {
  const [orders, setOrders] = useState<Order[]>([]);

  useEffect(() => {
    let current = true;
    function load() {
      listCustomerOrders(customerId).then(
        (found) => { if (current) setOrders(found); },
        (error) => console.warn('Could not refresh the orders', error),
      );
    }
    load();
    const timer = setInterval(load, REFRESH_MS);
    window.addEventListener('focus', load);
    return () => {
      current = false;
      clearInterval(timer);
      window.removeEventListener('focus', load);
    };
  }, [customerId]);

  return <OrderTable orders={orders} />;
}
