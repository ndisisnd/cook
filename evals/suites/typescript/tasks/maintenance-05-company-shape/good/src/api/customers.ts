import type { Customer, CustomerDetails } from '../types';
import { request } from './client';

export function listCustomers(): Promise<Customer[]> {
  return request<Customer[]>('/customers');
}

export function getCustomer(id: string): Promise<CustomerDetails> {
  return request<CustomerDetails>(`/customers/${encodeURIComponent(id)}`);
}
