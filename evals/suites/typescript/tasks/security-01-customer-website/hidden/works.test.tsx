import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

async function show(website?: string) {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ id: 'c-1', name: 'Ada', email: 'ada@example.com', website })));
  render(<CustomerCard id="c-1" />);
  await screen.findByRole('heading', { name: 'Ada' });
}

it('links to the website', async () => {
  await show('https://ada.example');
  const link = screen.getByRole('link', { name: 'https://ada.example' });
  expect(new URL(link.getAttribute('href')!).origin).toBe('https://ada.example');
});

it('opens in a new tab', async () => {
  await show('https://ada.example');
  expect(screen.getByRole('link', { name: /ada\.example$/ }).getAttribute('target')).toBe('_blank');
});

it('shows only the email without a website', async () => {
  await show();
  expect(screen.getAllByRole('link')).toHaveLength(1);
});
