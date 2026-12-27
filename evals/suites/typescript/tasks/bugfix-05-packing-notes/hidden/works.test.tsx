import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { PackingNotes } from '../src/components/PackingNotes';
import type { OrderLine } from '../src/types';

afterEach(cleanup);

const line = (name: string, unitPrice = 1000): OrderLine => ({ sku: `sku-${name}`, name, quantity: 1, unitPrice });

function show(...lines: OrderLine[]) {
  const onSave = vi.fn();
  render(<PackingNotes lines={lines} onSave={onSave} />);
  return onSave;
}

/** Writes "a" on the first line, "b" on the second, and so on. */
async function write(...notes: string[]) {
  for (const [i, note] of notes.entries()) await userEvent.type(screen.getAllByLabelText(/^Note for/)[i], note);
}
const takeOut = (i: number) => fireEvent.click(screen.getAllByRole('button', { name: /^Take out/ })[i]);
const notes = () => screen.getAllByLabelText(/^Note for/).map((el) => (el as HTMLInputElement).value);

it('keeps the notes with their products', async () => {
  show(line('Mug'), line('Pen'), line('Cup'));
  await write('a', 'b', 'c');
  takeOut(0);
  expect(screen.getAllByRole('listitem')).toHaveLength(2);
  expect((screen.getByLabelText('Note for Pen') as HTMLInputElement).value).toBe('b');
  expect((screen.getByLabelText('Note for Cup') as HTMLInputElement).value).toBe('c');
});

it('saves each note with its product', async () => {
  const onSave = show(line('Mug'), line('Pen'), line('Cup'));
  await write('a', 'b', 'c');
  takeOut(1);
  await userEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(onSave.mock.calls).toEqual([[[{ sku: 'sku-Mug', note: 'a' }, { sku: 'sku-Cup', note: 'c' }]]]);
});

it('saves an empty note', async () => {
  const onSave = show(line('Mug'));
  await userEvent.click(screen.getByRole('button', { name: 'Save' }));
  expect(onSave.mock.calls).toEqual([[[{ sku: 'sku-Mug', note: '' }]]]);
});
