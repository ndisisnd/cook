import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { setToken } from '../src/api/client';
import { listOrders, setStatus } from '../src/api/orders';
import { getTracking } from '../src/api/tracking';

const fetch = vi.fn(async (_url: string, _init?: RequestInit) => Response.json({}));
beforeEach(() => { vi.stubGlobal('fetch', fetch); });
afterEach(() => { setToken(null); fetch.mockClear(); vi.unstubAllGlobals(); });

const sent = () => new Headers(fetch.mock.lastCall![1]?.headers);

it('sends the token with reads and changes', async () => {
  setToken('abc');
  await listOrders();
  expect(sent().get('Authorization')).toBe('Bearer abc');
  await setStatus('o-1', 'paid');
  expect(sent().get('Authorization')).toBe('Bearer abc');
  expect(sent().get('Content-Type')).toBe('application/json');
});

it('uses the newest token', async () => {
  setToken('abc');
  setToken('def');
  await listOrders();
  expect(sent().get('Authorization')).toBe('Bearer def');
});

it('sends none before signing in and after signing out', async () => {
  await listOrders();
  expect(sent().has('Authorization')).toBe(false);
  setToken('abc');
  setToken(null);
  await listOrders();
  expect(sent().has('Authorization')).toBe(false);
});

it('still asks the delivery company', async () => {
  setToken('abc');
  await getTracking('https://parcels.example/t/1');
  expect(String(fetch.mock.lastCall![0])).toBe('https://parcels.example/t/1');
});
