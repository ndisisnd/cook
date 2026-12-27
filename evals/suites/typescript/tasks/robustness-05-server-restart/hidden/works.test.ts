import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { getOrder, listOrders } from '../src/api/orders';
import { order } from './helpers';

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

/** Answers one after the other; the last one is repeated. A number is a status, 'down' is no answer. */
function server(...answers: (number | 'down' | object)[]) {
  const fetch = vi.fn(async () => {
    const answer = answers.length > 1 ? answers.shift()! : answers[0];
    if (answer === 'down') throw new TypeError('fetch failed');
    return typeof answer === 'number' ? new Response('', { status: answer }) : Response.json(answer);
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

/** Lets all waiting pass and gives back the value or the error. */
async function finish(call: Promise<unknown>) {
  const done = call.then((value) => ({ value, error: undefined }), (error) => ({ value: undefined, error }));
  await vi.advanceTimersByTimeAsync(10_000);
  return done;
}

it('loads after a 503', async () => {
  const fetch = server(503, [order()]);
  expect((await finish(listOrders())).value).toEqual([order()]);
  expect(fetch).toHaveBeenCalledTimes(2);
});

it('loads when the server was gone, then answered 502', async () => {
  server('down', 502, order());
  expect((await finish(getOrder('o-1'))).value).toEqual(order());
});

it('gives up after three tries', async () => {
  const fetch = server(503);
  expect((await finish(listOrders())).error).toMatchObject({ status: 503 });
  expect(fetch).toHaveBeenCalledTimes(3);
});

it('waits before it tries again', async () => {
  const fetch = server(503);
  const call = listOrders().catch((error) => error);
  await vi.advanceTimersByTimeAsync(100);
  expect(fetch).toHaveBeenCalledTimes(1);
  await vi.advanceTimersByTimeAsync(10_000);
  await call;
  expect(fetch).toHaveBeenCalledTimes(3);
});
