import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it } from 'vitest';
import { ShelfMap } from '../src/components/ShelfMap';
import { StockTable } from '../src/components/StockTable';
import { pickList } from '../src/lib/picking';
import { setStock } from '../src/lib/stockStore';
import { order } from './helpers';

const item = (sku: string, name: string, available: number) => ({ sku, name, available, reorderAt: 5 });

beforeEach(() => setStock([item('B', 'Pen', 40), item('A', 'Mug', 7), item('C', 'Cup', 100), item('D', 'Bag', 7)]));
afterEach(cleanup);

const column = (n: number) => screen.getAllByRole('row').slice(1).map((r) => r.querySelectorAll('td')[n].textContent);

it('puts the fewest on top', () => {
  render(<StockTable />);
  expect(column(1)).toEqual(['7', '7', '40', '100']);
});

it('keeps items with the same number in their order', () => {
  render(<StockTable />);
  expect(column(0)).toEqual(['Mug', 'Bag', 'Pen', 'Cup']);
});

it('follows new numbers', () => {
  const { unmount } = render(<StockTable />);
  unmount();
  setStock([item('B', 'Pen', 40), item('A', 'Mug', 60), item('C', 'Cup', 0)]);
  render(<StockTable />);
  expect(column(0)).toEqual(['Cup', 'Pen', 'Mug']);
});

it('still shows the name, the number and the level', () => {
  render(<StockTable />);
  const pen = screen.getAllByRole('row').find((r) => r.textContent!.includes('Pen'))!;
  expect([...pen.querySelectorAll('td')].map((td) => td.textContent)).toEqual(['Pen', '40', '5']);
});

it('leaves the pick list and the map in the order of the shelves', () => {
  render(<StockTable />);
  expect(pickList(order())).toEqual(['1 x Pen', '2 x Mug']);
  render(<ShelfMap />);
  expect(screen.getAllByRole('listitem').map((li) => li.textContent)).toEqual(['Pen', 'Mug', 'Cup', 'Bag']);
});
