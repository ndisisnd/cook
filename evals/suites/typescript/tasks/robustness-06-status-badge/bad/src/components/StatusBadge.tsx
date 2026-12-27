import type { OrderStatus } from '../types';

const BADGES: Record<OrderStatus, { label: string; color: string }> = {
  pending: { label: 'Waiting for payment', color: 'amber' },
  paid: { label: 'Ready to ship', color: 'blue' },
  shipped: { label: 'On its way', color: 'green' },
  cancelled: { label: 'Cancelled', color: 'grey' },
};

export function StatusBadge({ status }: { status: OrderStatus }) {
  const { label, color } = BADGES[status];
  return <span className={`badge badge-${color}`}>{label}</span>;
}
