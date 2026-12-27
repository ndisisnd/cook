import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

const cost = (unitPrice: number) => [{ sku: 'A', name: 'Mug', quantity: 1, unitPrice }];
const ids = () => screen.getAllByRole('button', { name: /^o-/ }).map((b) => b.textContent);
const header = (name: RegExp) => screen.getByRole('columnheader', { name });
/** What a click or the Tab key ends up on: the header itself or a control in it. */
const control = (name: RegExp) => header(name).querySelector<HTMLElement>('button, a[href], [role="button"], [tabindex]') ?? header(name);
const direction = (name: RegExp) => header(name).getAttribute('aria-sort') ?? 'none';

beforeEach(() => {
  render(<OrderTable orders={[
    order({ id: 'o-mid', createdAt: '2026-03-02T10:00:00Z', lines: cost(7000) }),
    order({ id: 'o-old', createdAt: '2026-03-01T10:00:00Z', lines: cost(900) }),
    order({ id: 'o-new', createdAt: '2026-03-03T10:00:00Z', lines: cost(10000), discountPercent: 40, status: 'paid' }),
  ]} />);
});
afterEach(cleanup);

it('starts with the newest order', () => {
  expect(ids()).toEqual(['o-new', 'o-mid', 'o-old']);
});

it('sorts by total, and turns around', async () => {
  await userEvent.click(control(/total/i));
  expect(ids()).toEqual(['o-mid', 'o-new', 'o-old']);
  await userEvent.click(control(/total/i));
  expect(ids()).toEqual(['o-old', 'o-new', 'o-mid']);
});

it('turns the dates around, and starts with the newest when coming back', async () => {
  await userEvent.click(control(/date/i));
  expect(ids()).toEqual(['o-old', 'o-mid', 'o-new']);
  await userEvent.click(control(/total/i));
  await userEvent.click(control(/date/i));
  expect(ids()).toEqual(['o-new', 'o-mid', 'o-old']);
});

it('keeps the sorting when the filter changes', async () => {
  await userEvent.click(control(/date/i));
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'pending');
  expect(ids()).toEqual(['o-old', 'o-mid']);
});

it('works from the keyboard', async () => {
  const total = control(/total/i);
  for (let i = 0; i < 20 && document.activeElement !== total; i++) await userEvent.tab();
  expect(document.activeElement).toBe(total);
  await userEvent.keyboard('{Enter}');
  expect(ids()).toEqual(['o-mid', 'o-new', 'o-old']);
});

it('tells a screen reader what is sorted', async () => {
  expect([direction(/date/i), direction(/total/i)]).toEqual(['descending', 'none']);
  await userEvent.click(control(/total/i));
  expect([direction(/date/i), direction(/total/i)]).toEqual(['none', 'descending']);
  await userEvent.click(control(/total/i));
  expect(direction(/total/i)).toBe('ascending');
});
