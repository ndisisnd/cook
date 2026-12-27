import type { StockItem, Supplier } from '../types';

/** Items that we have to buy again. */
export function lowStock(items: StockItem[]): StockItem[] {
  return items.filter((item) => item.available <= item.reorderAt);
}

export function nextSupplier(suppliers: Supplier[]): Supplier | undefined {
  return [...suppliers].sort((a, b) => a.reorderAt.localeCompare(b.reorderAt))[0];
}
