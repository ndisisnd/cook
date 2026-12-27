import type { StockItem } from '../types';
import { request } from './client';

export function searchStock(query: string): Promise<StockItem[]> {
  return request<StockItem[]>(`/stock?q=${encodeURIComponent(query)}`);
}
