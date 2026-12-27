import { useEffect, useState } from 'react';
import { listOrders } from './api/orders';
import { OrderTable } from './components/OrderTable';
import type { Order } from './types';

export function App() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    listOrders().then(setOrders, () => setFailed(true));
  }, []);
  return (
    <main>
      <h1>Orders</h1>
      {failed ? <p role="alert">Could not load orders.</p> : <OrderTable orders={orders} />}
    </main>
  );
}
