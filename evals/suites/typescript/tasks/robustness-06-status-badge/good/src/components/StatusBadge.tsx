import type { OrderStatus } from '../types';

const BADGES: Record<OrderStatus, { label: string; color: string }> = {
  pending: { label: 'Waiting for payment', color: 'amber' },
  paid: { label: 'Ready to ship', color: 'blue' },
  shipped: { label: 'On its way', color: 'green' },
  cancelled: { label: 'Cancelled', color: 'grey' },
};

export function StatusBadge({ status }: { status: OrderStatus }) {
  // A newer server can send a status that this version does not know yet.
  const badge = Object.hasOwn(BADGES, status) ? BADGES[status] : { label: status, color: 'grey' };
  return <span className={`badge badge-${badge.color}`}>{badge.label}</span>;
}
