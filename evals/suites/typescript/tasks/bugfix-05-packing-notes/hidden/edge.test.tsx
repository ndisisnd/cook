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

it('keeps the notes when a product is on the order twice', async () => {
  show(line('Mug'), line('Mug', 500), line('Pen'));
  await write('whole', 'chipped', 'blue');
  takeOut(0);
  expect(notes()).toEqual(['chipped', 'blue']);
});

it('takes out the right one of three equal products', async () => {
  show(line('Mug'), line('Mug'), line('Mug'));
  await write('a', 'b', 'c');
  takeOut(1);
  expect(notes()).toEqual(['a', 'c']);
});
