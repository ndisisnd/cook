import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { getOrder, refund } from '../src/api/orders';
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

it.each([503, 'down'] as const)('sends a refund only once when the server says %s', async (answer) => {
  const fetch = server(answer);
  expect((await finish(refund('o-1', 500))).error).toBeInstanceOf(Error);
  expect(fetch).toHaveBeenCalledTimes(1);
});

it('does not ask again for an order that does not exist', async () => {
  const fetch = server(404);
  expect((await finish(getOrder('nope'))).error).toMatchObject({ status: 404 });
  expect(fetch).toHaveBeenCalledTimes(1);
});
