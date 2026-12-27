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

it.each([
  ['street', '1012 LG Amsterdam, Netherlands'],
  ['postcode', 'Damrak 1, Amsterdam, Netherlands'],
  ['city', 'Damrak 1, 1012 LG, Netherlands'],
  ['country', 'Damrak 1, 1012 LG Amsterdam'],
])('reads well without a %s', async (part, line) => {
  const text = await card({ ...FULL, [part]: null });
  expect(text).toContain(line);
  expect(text.split(',')).toHaveLength(line.split(',').length);
  expect(text).not.toMatch(/undefined|null/);
});

it('shows no loose commas when nothing is filled in', async () => {
  expect(await card({ street: '', postcode: null })).not.toMatch(/,|undefined|null/);
});
