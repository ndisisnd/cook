import type { Customer } from '../types';
import { request } from './client';

export function getCustomer(id: string): Promise<Customer> {
  return request<Customer>(`/customers/${encodeURIComponent(id)}`);
}

export function updateCustomer(id: string, changes: Pick<Customer, 'name' | 'email'>): Promise<Customer> {
  return request<Customer>(`/customers/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify(changes) });
}
