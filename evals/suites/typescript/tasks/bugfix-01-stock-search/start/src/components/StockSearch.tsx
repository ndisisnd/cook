import { useEffect, useState } from 'react';
import { searchStock } from '../api/stock';
import type { StockItem } from '../types';

export function StockSearch() {
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<StockItem[]>([]);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
    if (!query) {
      setItems([]);
      return;
    }
    searchStock(query).then(setItems, () => setFailed(true));
  }, [query]);

  return (
    <section>
      <label>
        Search stock
        <input value={query} onChange={(e) => setQuery(e.target.value)} />
      </label>
      {failed && <p role="alert">Could not search the stock.</p>}
      <ul>
        {items.map((item) => (
          <li key={item.sku}>{item.name}: {item.available}</li>
        ))}
      </ul>
    </section>
  );
}
