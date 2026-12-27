import type { StockItem, Supplier } from '../types';
import { request } from './client';

export function listStock(): Promise<StockItem[]> {
  return request<StockItem[]>('/stock?fields=sku,name,available,minimum');
}

export function listSuppliers(): Promise<Supplier[]> {
  return request<Supplier[]>('/suppliers?fields=id,name,reorderAt');
}
