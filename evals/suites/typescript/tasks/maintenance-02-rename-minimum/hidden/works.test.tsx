import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { listStock, listSuppliers } from '../src/api/stock';
import { StockTable } from '../src/components/StockTable';
import { SupplierList } from '../src/components/SupplierList';
import { lowStock } from '../src/lib/stock';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const items = [
  { sku: 'A', name: 'Mug', available: 3, minimum: 7 },
  { sku: 'B', name: 'Pen', available: 90, minimum: 20 },
];
const suppliers = [
  { id: 's-1', name: 'Clay & Co', reorderAt: '2026-04-09' },
  { id: 's-2', name: 'Inkwell', reorderAt: '2026-04-02' },
];

it('finds low stock with the new name', () => expect(lowStock(items as never).map((i) => i.sku)).toEqual(['A']));

it('shows the level in the table', () => {
  render(<StockTable items={items as never} />);
  const cells = screen.getAllByRole('row').slice(1).map((row) => [...row.querySelectorAll('td')].map((c) => c.textContent));
  expect(cells).toEqual([['A', 'Mug', '3', '7'], ['B', 'Pen', '90', '20']]);
});

it('keeps the other columns', () => {
  render(<StockTable items={items as never} />);
  expect(screen.getAllByRole('columnheader').slice(0, 3).map((th) => th.textContent)).toEqual(['SKU', 'Name', 'In stock']);
  expect(screen.getAllByRole('cell').slice(0, 3).map((td) => td.textContent)).toEqual(['A', 'Mug', '3']);
});

it('asks the server for the new name', async () => {
  const fetch = vi.fn(async (_url: string) => Response.json(items));
  vi.stubGlobal('fetch', fetch);
  await listStock();
  expect(String(fetch.mock.calls[0][0])).not.toContain('reorderAt');
  expect(String(fetch.mock.calls[0][0])).toContain('minimum');
});

it('still knows when we order from a supplier', async () => {
  render(<SupplierList suppliers={suppliers as never} />);
  expect(screen.getAllByRole('listitem').map((li) => li.textContent)).toEqual([
    'Clay & Co, next order 9 Apr 2026', 'Inkwell, next order 2 Apr 2026 (first)',
  ]);
  const fetch = vi.fn(async (_url: string) => Response.json(suppliers));
  vi.stubGlobal('fetch', fetch);
  await listSuppliers();
  expect(String(fetch.mock.calls[0][0])).toContain('reorderAt');
});
