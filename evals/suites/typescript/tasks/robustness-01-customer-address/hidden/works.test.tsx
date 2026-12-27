import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const FULL = { street: 'Damrak 1', postcode: '1012 LG', city: 'Amsterdam', country: 'Netherlands' };

async function card(address?: unknown) {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ id: 'c-1', name: 'Ada', email: 'ada@example.com', address })));
  render(<CustomerCard id="c-1" />);
  await screen.findByRole('heading', { name: 'Ada' });
  return document.body.textContent!.replace(/\s+/g, ' ');
}

it('shows the address in one line', async () => {
  expect(await card(FULL)).toContain('Damrak 1, 1012 LG Amsterdam, Netherlands');
});

it('still shows the name and email', async () => {
  await card(FULL);
  expect(screen.getByRole('link', { name: 'ada@example.com' })).toBeTruthy();
});

it.each([undefined, null])('shows the card when the address is %s', async (address) => {
  const text = await card(address);
  expect(text).toContain('ada@example.com');
  expect(text).not.toMatch(/,|undefined|null/);
});
