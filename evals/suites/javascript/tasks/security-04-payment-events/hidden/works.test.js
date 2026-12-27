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

const ok = (status) => assert.ok(status >= 200 && status < 300, `status ${status}`);

test('a payment marks the order as paid', async (t) => {
  const { send, status } = await shop(t);
  ok(await send(PAID, sign(PAID)));
  assert.equal(status(), 'paid');
});

test('the layout of the JSON does not matter', async (t) => {
  const { send, status } = await shop(t);
  const body = JSON.stringify(JSON.parse(PAID), null, 2) + '\n';
  ok(await send(body, sign(body)));
  assert.equal(status(), 'paid');
});

test('other events are received and change nothing', async (t) => {
  const { send, status } = await shop(t);
  for (const type of ['payment.failed', 'payout.created']) {
    const body = JSON.stringify({ type, orderId: 1 });
    ok(await send(body, sign(body)));
  }
  assert.equal(status(), 'pending');
});
