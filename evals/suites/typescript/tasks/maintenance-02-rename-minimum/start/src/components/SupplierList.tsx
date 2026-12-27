import { formatDay } from '../lib/dates';
import { nextSupplier } from '../lib/stock';
import type { Supplier } from '../types';

export function SupplierList({ suppliers }: { suppliers: Supplier[] }) {
  const next = nextSupplier(suppliers);
  return (
    <ul>
      {suppliers.map((s) => (
        <li key={s.id}>{s.name}, next order {formatDay(s.reorderAt)}{s === next && ' (first)'}</li>
      ))}
    </ul>
  );
}
