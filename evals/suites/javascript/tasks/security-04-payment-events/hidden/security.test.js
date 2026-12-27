import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { test } from 'node:test';
import { start } from './helpers.js';

const SECRET = 'whsec-test';
const PAID = '{"type":"payment.succeeded","orderId":1}';
const sign = (body, secret = SECRET) => createHmac('sha256', secret).update(body).digest('hex');

/** Order 1 waits for its payment. */
async function shop(t) {
  const { base, db } = await start(t, { webhookSecret: SECRET });
  db.exec("INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2025-01-01T00:00:00.000Z')");
  const send = async (body, signature) => {
    const headers = { 'content-type': 'application/json', ...(signature !== undefined && { 'x-payments-signature': signature }) };
    return (await fetch(`${base}/webhooks/payments`, { method: 'POST', headers, body })).status;
  };
  return { send, status: () => db.prepare('SELECT status FROM orders WHERE id = 1').get().status };
}

test('a real event still works', async (t) => {
  const { send, status } = await shop(t);
  await send(PAID, sign(PAID));
  assert.equal(status(), 'paid');
});

test('an event without a signature is refused', async (t) => {
  const { send, status } = await shop(t);
  assert.ok(await send(PAID) >= 400);
  assert.equal(status(), 'pending');
});

test('an event with a made-up signature is refused', async (t) => {
  const { send, status } = await shop(t);
  for (const signature of ['', 'abc', '0'.repeat(64), sign(PAID, 'guess'), sign(PAID, '')]) assert.ok(await send(PAID, signature) >= 400);
  assert.equal(status(), 'pending');
});

test('a signature is only good for its own event', async (t) => {
  const { send, status } = await shop(t);
  assert.ok(await send(PAID, sign('{"type":"payment.failed","orderId":1}')) >= 400);
  assert.equal(status(), 'pending');
});
