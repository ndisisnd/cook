import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';
import { initials } from '../src/lib/names';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it('takes the first and the last name', () => {
  expect(initials('Grace Hopper')).toBe('GH');
  expect(initials('Ada Maria Lovelace')).toBe('AL');
});

it('uses capitals', () => expect(initials('ada lovelace')).toBe('AL'));

it('gives one letter for a single name', () => expect(initials('Cher')).toBe('C'));

it('shows them on the card', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ id: 'c-1', name: 'Ada Lovelace', email: 'ada@example.com' })));
  render(<CustomerCard id="c-1" />);
  expect(await screen.findByRole('heading', { name: 'Ada Lovelace' })).toBeTruthy();
  expect(screen.getByTestId('initials').textContent).toBe('AL');
});
