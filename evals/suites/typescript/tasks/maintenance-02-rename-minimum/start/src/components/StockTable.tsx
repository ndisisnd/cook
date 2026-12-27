import { lowStock } from '../lib/stock';
import type { StockItem } from '../types';

const COLUMNS = [
  { key: 'sku', title: 'SKU' },
  { key: 'name', title: 'Name' },
  { key: 'available', title: 'In stock' },
  { key: 'reorderAt', title: 'Reorder level' },
];

export function StockTable({ items }: { items: StockItem[] }) {
  const low = lowStock(items);
  return (
    <table>
      <thead>
        <tr>{COLUMNS.map((c) => <th key={c.key}>{c.title}</th>)}</tr>
      </thead>
      <tbody>
        {items.map((item) => (
          <tr key={item.sku} className={low.includes(item) ? 'low' : undefined}>
            {COLUMNS.map((c) => <td key={c.key}>{item[c.key as keyof StockItem]}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
