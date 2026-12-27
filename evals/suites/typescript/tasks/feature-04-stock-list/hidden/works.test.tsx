import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { StockList } from '../src/components/StockList';
import type { StockItem } from '../src/types';

afterEach(cleanup);

const item = (name: string, available: number, reorderAt = 5): StockItem => ({ sku: `sku-${name}`, name, available, reorderAt });
const rows = () => screen.getAllByRole('row').slice(1).map((r) => [...r.children].map((c) => c.textContent?.trim()));

it('shows each product', () => {
  render(<StockList items={[item('Mug', 12)]} />);
  expect(screen.getAllByRole('columnheader').map((h) => h.textContent)).toEqual(['Product', 'SKU', 'Available', 'State']);
  expect(rows()).toEqual([['Mug', 'sku-Mug', '12', 'OK']]);
});

it('knows the state', () => {
  render(<StockList items={[item('A', 0), item('B', 4), item('C', 5), item('D', 6)]} />);
  expect(rows().map((r) => r[3])).toEqual(['Out of stock', 'Low', 'Low', 'OK']);
});

it('puts the most urgent first, then goes by name', () => {
  render(<StockList items={[item('Vase', 50), item('Pen', 9, 10), item('Bowl', 60), item('Mug', 0), item('Cup', 9, 10), item('Fork', 7, 2)]} />);
  expect(rows().map((r) => r[0])).toEqual(['Mug', 'Cup', 'Pen', 'Bowl', 'Fork', 'Vase']);
});

it('counts what to reorder', () => {
  render(<StockList items={[item('A', 0), item('B', 4), item('C', 5), item('D', 6)]} />);
  expect(document.body.textContent).toContain('3 products to reorder');
});

it('says nothing when there is enough', () => {
  render(<StockList items={[item('A', 9)]} />);
  expect(document.body.textContent).not.toMatch(/to reorder/);
});
