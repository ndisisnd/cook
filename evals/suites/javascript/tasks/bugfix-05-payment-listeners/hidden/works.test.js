import assert from 'node:assert/strict';
import { test } from 'node:test';
import { EventEmitter } from 'node:events';
import { setImmediate as later } from 'node:timers/promises';
import { waitForPayment } from '../src/services/payments.js';

const listeners = (bus) => bus.eventNames().reduce((sum, name) => sum + bus.listenerCount(name), 0);

/** Listening once for the whole app is fine. More listeners with every wait is not. */
async function sameAfterMore(bus, waitOnce) {
  await waitOnce(1);
  await later();
  const after = listeners(bus);
  for (const id of [2, 3, 4]) await waitOnce(id);
  await later();
  assert.equal(listeners(bus), after);
}

test('no more listeners after every payment', async () => {
  const bus = new EventEmitter();
  await sameAfterMore(bus, async (orderId) => {
    const waiting = waitForPayment(bus, orderId, 500);
    bus.emit('paid', { orderId, amount: 500 });
    assert.deepEqual(await waiting, { orderId, amount: 500 });
  });
});

test('no more listeners after every failed payment', async () => {
  const bus = new EventEmitter();
  await sameAfterMore(bus, async (orderId) => {
    const waiting = waitForPayment(bus, orderId, 500);
    bus.emit('payment_failed', { orderId });
    await assert.rejects(waiting, { status: 402 });
  });
});

test('no more listeners after every payment that never comes', async () => {
  const bus = new EventEmitter();
  await sameAfterMore(bus, (orderId) => assert.rejects(waitForPayment(bus, orderId, 5), { status: 504 }));
});
