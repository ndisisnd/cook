import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

afterEach(cleanup);

const many = (n: number) => Array.from({ length: n }, (_, i) => order({ id: `o-${i + 1}`, status: i < 5 ? 'paid' : 'pending', createdAt: new Date(Date.UTC(2026, 0, i + 1)).toISOString() }));
const ids = () => screen.queryAllByRole('button', { name: /^o-/ }).map((b) => b.textContent);

async function toLastPage() {
  await userEvent.click(screen.getByRole('button', { name: /next/i }));
  await userEvent.click(screen.getByRole('button', { name: /next/i }));
}

it('shows the matching orders when the filter is changed on a later page', async () => {
  render(<OrderTable orders={many(45)} />);
  await toLastPage();
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  expect(ids()).toEqual(['o-5', 'o-4', 'o-3', 'o-2', 'o-1']);
  expect(document.body.textContent).not.toMatch(/Page [2-9]/);
});

it('still shows orders when the list gets shorter', async () => {
  const { rerender } = render(<OrderTable orders={many(45)} />);
  await toLastPage();
  rerender(<OrderTable orders={many(10)} />);
  expect(ids()).toHaveLength(10);
  expect(document.body.textContent).not.toMatch(/Page [2-9]/);
});
