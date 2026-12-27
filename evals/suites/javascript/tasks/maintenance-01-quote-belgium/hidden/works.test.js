import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** A basket of `mugs` mugs (10.00) and `pens` pens (2.50). */
const basket = (mugs, pens) => [...(mugs ? [{ productId: 1, quantity: mugs }] : []), ...(pens ? [{ productId: 2, quantity: pens }] : [])];

async function shop(t) {
  const { call } = await start(t);
  return (body) => call('POST', '/quotes', { body });
}

test('Belgium: free delivery from 75 euros', async (t) => {
  const quote = await shop(t);
  const free = (await quote({ items: basket(7, 2), country: 'BE' })).json;
  assert.equal(free.subtotal, 7500);
  assert.equal(free.delivery, 0);
  assert.equal(free.total, 7500);
  assert.equal((await quote({ items: basket(7, 1), country: 'BE' })).json.delivery, 795);
});

test('Belgium: the discount counts, and express still costs extra', async (t) => {
  const quote = await shop(t);
  assert.equal((await quote({ items: basket(8), country: 'BE', coupon: 'WELCOME10' })).json.delivery, 795);
  assert.equal((await quote({ items: basket(8), country: 'BE', express: true })).json.delivery, 1000);
});

test('other countries pay what they paid', async (t) => {
  const quote = await shop(t);
  const delivery = async (country, mugs) => (await quote({ items: basket(mugs), country })).json.delivery;
  assert.deepEqual([await delivery('NL', 4), await delivery('NL', 5)], [495, 0]);
  assert.deepEqual([await delivery('DE', 9), await delivery('FR', 9), await delivery('LU', 9)], [795, 995, 995]);
  assert.equal((await quote({ items: basket(9), country: 'US' })).status, 400);
});

test('older ways to send a basket still work', async (t) => {
  const quote = await shop(t);
  assert.equal((await quote({ items: [{ id: 1, qty: 2 }] })).json.total, 2495);
  assert.equal((await quote({ item: { productId: 1, quantity: 1 }, country: 'nl' })).json.total, 1495);
});

test('the same product twice is one line, with its bulk price', async (t) => {
  const quote = await shop(t);
  const { json } = await quote({ items: [{ productId: 2, quantity: 6 }, { productId: 2, quantity: 4 }] });
  assert.deepEqual(json.lines, [{ productId: 2, name: 'Pen', quantity: 10, unitPrice: 250, amount: 2375 }]);
  assert.equal(json.total, 2870);
});

test('coupons still work', async (t) => {
  const quote = await shop(t);
  assert.equal((await quote({ items: basket(1), coupon: ' freeship ' })).json.total, 1000);
  assert.equal((await quote({ items: basket(0, 1), coupon: 'FIVER' })).json.total, 495);
  assert.equal((await quote({ items: basket(1), coupon: 'NOPE' })).status, 400);
});
