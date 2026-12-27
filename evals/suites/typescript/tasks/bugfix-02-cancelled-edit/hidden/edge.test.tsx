import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { OrderEditor } from '../src/components/OrderEditor';
import { order } from './helpers';

afterEach(cleanup);

function edit(o = order()) {
  const onSave = vi.fn();
  const onCancel = vi.fn();
  return { o, onSave, onCancel, ...render(<OrderEditor order={o} onSave={onSave} onCancel={onCancel} />) };
}

const setMugs = (value: string) => fireEvent.change(screen.getByLabelText('Mug'), { target: { value } });
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }));

it('leaves the order alone when the editor is closed in another way', () => {
  const { o, unmount } = edit();
  setMugs('3');
  unmount();
  expect(o).toEqual(order());
});

it('does not change the list before the order is saved', () => {
  const { o } = edit();
  setMugs('3');
  setMugs('4');
  expect(o).toEqual(order());
});
