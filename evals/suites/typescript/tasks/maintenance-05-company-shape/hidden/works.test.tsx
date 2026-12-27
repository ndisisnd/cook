import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';
import { CustomerList } from '../src/components/CustomerList';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const ada = { id: 'c-1', name: 'Ada', email: 'ada@example.com' };

async function show(customer: object) {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json(customer)));
  const { container } = render(<CustomerCard id="c-1" />);
  await screen.findByRole('heading', { name: 'Ada' });
  return container.textContent!;
}

it('shows the company and the VAT number', async () => {
  expect(await show({ ...ada, company: { name: 'Clay & Co', vat: 'IE6388047V' } })).toContain('Clay & Co (VAT IE6388047V)');
});

it('leaves nothing behind for a private customer', async () => {
  expect(await show({ ...ada, company: { name: 'Inkwell', vat: 'PT501964843' } })).toContain('Inkwell (VAT PT501964843)');
  cleanup();
  expect(await show(ada)).not.toMatch(/undefined|null|VAT/);
});

it('still shows the company in the list', () => {
  const listed = [ada, { ...ada, id: 'c-2', name: 'Bo', company: 'Zink' }, { ...ada, id: 'c-3', name: 'Cy', company: 'Aalto' }];
  render(<CustomerList customers={listed as never} onOpen={() => {}} />);
  expect(screen.getAllByRole('button').map((b) => b.textContent)).toEqual(['Aalto, Cy', 'Ada', 'Zink, Bo']);
});
