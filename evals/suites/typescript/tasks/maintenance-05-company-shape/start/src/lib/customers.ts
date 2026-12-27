import type { Customer } from '../types';

/** The company if there is one, else the person. */
export function displayName(customer: Customer): string {
  return customer.company ? `${customer.company}, ${customer.name}` : customer.name;
}

export function byDisplayName(customers: Customer[]): Customer[] {
  return [...customers].sort((a, b) => displayName(a).localeCompare(displayName(b)));
}
