import { getStock } from '../lib/stockStore';

export function StockTable() {
  const items = getStock();
  return (
    <table>
      <thead>
        <tr><th>Item</th><th>In stock</th><th>Reorder at</th></tr>
      </thead>
      <tbody>
        {items.map((item) => (
          <tr key={item.sku}>
            <td>{item.name}</td>
            <td>{item.available}</td>
            <td>{item.reorderAt}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
