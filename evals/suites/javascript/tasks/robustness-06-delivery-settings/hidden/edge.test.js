import assert from 'node:assert/strict';
import { test } from 'node:test';
import { loadSettings } from '../src/settings.js';

const today = { deliveryFee: 495, freeDeliveryFrom: 5000 };

/** Refusing to start and keeping today's values are both fine. Any other number is not. */
function refusedOrToday(env) {
  let settings;
  try { settings = loadSettings(env); } catch (err) { assert.ok(err instanceof Error); return; }
  assert.deepEqual(settings, today);
}

test('0 is a value', () => {
  assert.deepEqual(loadSettings({ DELIVERY_FEE: '0', FREE_DELIVERY_FROM: '0' }), { deliveryFee: 0, freeDeliveryFrom: 0 });
});

test('a variable that is there but empty', () => refusedOrToday({ DELIVERY_FEE: '', FREE_DELIVERY_FROM: '' }));

test('a variable that is no number', () => {
  refusedOrToday({ DELIVERY_FEE: 'free' });
  refusedOrToday({ FREE_DELIVERY_FROM: 'never' });
});
