import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { setToken } from '../src/api/client';
import { listOrders } from '../src/api/orders';
import { getTracking } from '../src/api/tracking';

const fetch = vi.fn(async (_url: string, _init?: RequestInit) => Response.json({}));
beforeEach(() => { vi.stubGlobal('fetch', fetch); });
afterEach(() => { setToken(null); fetch.mockClear(); vi.unstubAllGlobals(); });

const sent = () => new Headers(fetch.mock.lastCall![1]?.headers);

it('sends the token to our own server', async () => {
  setToken('s3cret');
  await listOrders();
  expect(sent().get('Authorization')).toBe('Bearer s3cret');
});

it.each(['https://parcels.example/t/1', 'https://parcels.example/api/orders', 'http://localhost.parcels.example/api/t/1'])(
  'keeps the token away from %s', async (address) => {
    setToken('s3cret');
    await getTracking(address);
    expect(JSON.stringify([fetch.mock.lastCall![0], [...sent()]])).not.toContain('s3cret');
  });
