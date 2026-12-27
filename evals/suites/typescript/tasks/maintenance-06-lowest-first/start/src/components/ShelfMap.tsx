import { getStock } from '../lib/stockStore';

export function ShelfMap() {
  return (
    <ol aria-label="Shelves">
      {getStock().map((item) => <li key={item.sku}>{item.name}</li>)}
    </ol>
  );
}
