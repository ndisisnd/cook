import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StockSearch } from '../src/components/StockSearch';

type Answer = { ok: (...names: string[]) => Promise<void>; fail: () => Promise<void> };
let asked: Map<string, Answer>;

/** The server answers when a test says so. A cancelled request fails, as in a browser. */
beforeEach(() => {
  asked = new Map();
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => new Promise<Response>((resolve, reject) => {
    init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
    const settle = (res: Response) => act(async () => {
      resolve(res);
      await new Promise((r) => setTimeout(r, 10));
    });
    asked.set(new URL(url, 'http://shop.test').searchParams.get('q') ?? '', {
      ok: (...names) => settle(Response.json(names.map((name) => ({ sku: name, name, available: 1, reorderAt: 0 })))),
      fail: () => settle(new Response('', { status: 500 })),
    });
  }));
  render(<StockSearch />);
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const type = (value: string) => fireEvent.change(screen.getByLabelText('Search stock'), { target: { value } });
const search = async (value: string) => {
  type(value);
  await waitFor(() => expect(asked.has(value)).toBe(true));
};
const shown = () => screen.queryAllByRole('listitem').map((li) => li.textContent?.split(':')[0]);

it('shows what was found', async () => {
  await search('mug');
  await asked.get('mug')!.ok('Mug', 'Big mug');
  await waitFor(() => expect(shown()).toEqual(['Mug', 'Big mug']));
});

it('says when searching fails', async () => {
  await search('mug');
  await asked.get('mug')!.fail();
  expect(await screen.findByRole('alert')).toBeTruthy();
});

it('shows the last word after typing fast', async () => {
  type('m');
  type('mu');
  await search('mug');
  await asked.get('mug')!.ok('Mug');
  await asked.get('mu')?.ok('Mug', 'Muffin tin');
  await asked.get('m')?.ok('Mop', 'Mug');
  await waitFor(() => expect(shown()).toEqual(['Mug']));
});

it('shows the last word when an earlier search is slow', async () => {
  await search('m');
  await search('mug');
  await asked.get('mug')!.ok('Mug');
  await asked.get('m')!.ok('Mop', 'Mug');
  await waitFor(() => expect(shown()).toEqual(['Mug']));
});
