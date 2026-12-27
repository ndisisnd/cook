import assert from 'node:assert/strict';
import { test } from 'node:test';
import { loadSettings } from '../src/settings.js';
import { start } from './helpers.js';

const cost = async (call, total) => (await call('GET', `/delivery?total=${total}`)).json.cost;

test('reads both settings', () => {
  assert.deepEqual(loadSettings({ DELIVERY_FEE: '695', FREE_DELIVERY_FROM: '7500' }), { deliveryFee: 695, freeDeliveryFrom: 7500 });
});

test('what is not set stays as it is', () => {
  assert.deepEqual(loadSettings({}), { deliveryFee: 495, freeDeliveryFrom: 5000 });
  assert.deepEqual(loadSettings({ DELIVERY_FEE: '695' }), { deliveryFee: 695, freeDeliveryFrom: 5000 });
});

test('the service uses the settings', async (t) => {
  const { call } = await start(t, { deliveryFee: 695, freeDeliveryFrom: 7500 });
  assert.equal(await cost(call, 7499), 695);
  assert.equal(await cost(call, 7500), 0);
});

test('without settings the service works as before', async (t) => {
  const { call } = await start(t);
  assert.equal(await cost(call, 4999), 495);
  assert.equal(await cost(call, 5000), 0);
});
