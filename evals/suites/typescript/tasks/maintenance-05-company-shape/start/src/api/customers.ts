import type { Customer } from '../types';
import { request } from './client';

export function listCustomers(): Promise<Customer[]> {
  return request<Customer[]>('/customers');
}

export function getCustomer(id: string): Promise<Customer> {
  return request<Customer>(`/customers/${encodeURIComponent(id)}`);
}
