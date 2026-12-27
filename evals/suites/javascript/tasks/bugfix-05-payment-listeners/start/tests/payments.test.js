import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EventEmitter } from 'node:events';
import { waitForPayment } from '../src/services/payments.js';

test('gives the payment of this order', async () => {
  const bus = new EventEmitter();
  const waiting = waitForPayment(bus, 7, 40);
  bus.emit('paid', { orderId: 8 });
  bus.emit('paid', { orderId: 7, amount: 500 });
  assert.deepEqual(await waiting, { orderId: 7, amount: 500 });
});

test('stops waiting in the end', async () => {
  await assert.rejects(waitForPayment(new EventEmitter(), 7, 5), { status: 504 });
});
