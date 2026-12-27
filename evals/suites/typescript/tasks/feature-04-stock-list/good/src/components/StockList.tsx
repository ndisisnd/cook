import type { StockItem } from '../types';

const STATES = ['Out of stock', 'Low', 'OK'] as const;

function stateOf(item: StockItem): (typeof STATES)[number] {
  if (item.available <= 0) return 'Out of stock';
  return item.available <= item.reorderAt ? 'Low' : 'OK';
}

export function StockList({ items }: { items: StockItem[] }) {
  const rows = [...items].sort(
    (a, b) => STATES.indexOf(stateOf(a)) - STATES.indexOf(stateOf(b)) || a.name.localeCompare(b.name),
  );
  const toReorder = items.filter((item) => stateOf(item) !== 'OK').length;
  return (
    <section>
      {toReorder > 0 && <p>{`${toReorder} ${toReorder === 1 ? 'product' : 'products'} to reorder`}</p>}
      <table>
        <thead>
          <tr><th>Product</th><th>SKU</th><th>Available</th><th>State</th></tr>
        </thead>
        <tbody>
          {rows.map((item) => (
            <tr key={item.sku}>
              <td>{item.name}</td>
              <td>{item.sku}</td>
              <td>{item.available}</td>
              <td>{stateOf(item)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
