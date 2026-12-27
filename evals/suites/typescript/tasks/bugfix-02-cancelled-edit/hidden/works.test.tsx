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

it('shows the new quantity and total while editing', () => {
  edit();
  setMugs('3');
  expect((screen.getByLabelText('Mug') as HTMLInputElement).value).toBe('3');
  expect(document.body.textContent).toContain('€35.00');
});

it('saves the changed order', () => {
  const { onSave } = edit();
  setMugs('3');
  click('Save');
  expect(onSave).toHaveBeenCalledTimes(1);
  expect(onSave.mock.calls[0][0]).toMatchObject({ id: 'o-1', lines: [{ sku: 'A', quantity: 3 }, { sku: 'B', quantity: 1 }] });
});

it('leaves the order alone after Cancel', () => {
  const { o, onCancel, onSave } = edit();
  setMugs('3');
  click('Cancel');
  expect(onCancel).toHaveBeenCalledTimes(1);
  expect(onSave).not.toHaveBeenCalled();
  expect(o).toEqual(order());
});
