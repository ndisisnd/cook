import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { StockList } from '../src/components/StockList';
import type { StockItem } from '../src/types';

afterEach(cleanup);

const item = (name: string, available: number, reorderAt = 5): StockItem => ({ sku: `sku-${name}`, name, available, reorderAt });

it('treats oversold as out of stock', () => {
  render(<StockList items={[item('Mug', -3)]} />);
  expect(screen.getByText('Out of stock')).toBeTruthy();
});

it('says one product, not one products', () => {
  render(<StockList items={[item('Mug', 0)]} />);
  expect(document.body.textContent).toContain('1 product to reorder');
});

it('leaves the given list as it was', () => {
  const items = [item('Mug', 9), item('Bowl', 0)];
  render(<StockList items={items} />);
  expect(items.map((i) => i.name)).toEqual(['Mug', 'Bowl']);
});
