import type { StockItem } from '../types';

let items: StockItem[] = [];

/** Keeps the stock as the server sent it: in the order of the shelves. */
export function setStock(next: StockItem[]): void {
  items = next;
}

export function getStock(): StockItem[] {
  return items;
}

export function findItem(sku: string): StockItem | undefined {
  return items.find((item) => item.sku === sku);
}
