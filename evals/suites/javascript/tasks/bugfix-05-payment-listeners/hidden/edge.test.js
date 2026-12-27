import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EventEmitter } from 'node:events';
import { setImmediate as later } from 'node:timers/promises';
import { waitForPayment } from '../src/services/payments.js';

const timers = () => process.getActiveResourcesInfo().filter((name) => name === 'Timeout').length;

test('no timer is left after a payment', async () => {
  const bus = new EventEmitter();
  const before = timers();
  const waiting = [1, 2, 3].map((id) => waitForPayment(bus, id, 500));
  for (const orderId of [1, 2, 3]) bus.emit('paid', { orderId });
  await Promise.all(waiting);
  await later();
  assert.ok(timers() <= before);
});

test('the payment of one order does not end the wait for another', async () => {
  const bus = new EventEmitter();
  const first = waitForPayment(bus, 1, 500);
  const second = waitForPayment(bus, 2, 500);
  bus.emit('payment_failed', { orderId: 1 });
  await assert.rejects(first, { status: 402 });
  bus.emit('paid', { orderId: 3 });
  bus.emit('paid', { orderId: 2, amount: 5 });
  assert.deepEqual(await second, { orderId: 2, amount: 5 });
});
