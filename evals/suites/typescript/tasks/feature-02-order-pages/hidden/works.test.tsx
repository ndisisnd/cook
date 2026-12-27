import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

afterEach(cleanup);

/** o-1 is the oldest. */
const many = (n: number) => Array.from({ length: n }, (_, i) => order({ id: `o-${i + 1}`, createdAt: new Date(Date.UTC(2026, 0, i + 1)).toISOString() }));
const ids = () => screen.getAllByRole('button', { name: /^o-/ }).map((b) => b.textContent);
const click = (name: RegExp) => userEvent.click(screen.getByRole('button', { name }));

function off(name: RegExp): boolean {
  const b = screen.getByRole('button', { name });
  return b.hasAttribute('disabled') || b.getAttribute('aria-disabled') === 'true';
}

it('shows the 20 newest orders first', () => {
  render(<OrderTable orders={many(45)} />);
  expect(ids()).toEqual(Array.from({ length: 20 }, (_, i) => `o-${45 - i}`));
  expect(document.body.textContent).toContain('Page 1 of 3');
});

it('goes to the next pages and back', async () => {
  render(<OrderTable orders={many(45)} />);
  await click(/next/i);
  expect(ids()[0]).toBe('o-25');
  expect(document.body.textContent).toContain('Page 2 of 3');
  await click(/next/i);
  expect(ids()).toEqual(['o-5', 'o-4', 'o-3', 'o-2', 'o-1']);
  await click(/previous/i);
  expect(ids()).toHaveLength(20);
  expect(document.body.textContent).toContain('Page 2 of 3');
});

it('stops at both ends', async () => {
  render(<OrderTable orders={many(40)} />);
  expect([off(/previous/i), off(/next/i)]).toEqual([true, false]);
  await click(/next/i);
  expect(ids()).toHaveLength(20);
  expect([off(/previous/i), off(/next/i)]).toEqual([false, true]);
});
