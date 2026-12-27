import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const ok = (res) => assert.ok(res.status >= 200 && res.status < 300, `status ${res.status}`);
const refused = (res) => assert.ok(res.status >= 400 && res.status < 500, `status ${res.status}`);

/** A shop with a mailbox and a clock that the test can move. */
async function shop(t) {
  const clock = { time: Date.parse('2025-03-01T12:00:00Z') };
  const mails = [];
  let arrived;
  const mailer = { async send(mail) { mails.push(mail); arrived?.(); } };
  const { call } = await start(t, { mailer, now: () => new Date(clock.time) });
  const forgot = (email) => call('POST', '/password/forgot', { body: { email } });
  const reset = (token, password) => call('POST', '/password/reset', { body: { token, password } });
  const login = (password) => call('POST', '/login', { body: { email: 'ada@example.com', password } });
  /** Asks for a link and takes the token from the mail, which may come after the answer. */
  async function getToken() {
    const mail = new Promise((done) => { arrived = done; });
    const res = await forgot('ada@example.com');
    ok(res);
    await mail;
    const [, token] = mails.at(-1).text.match(/https:\/\/shop\.example\/reset\?token=([\w%.~-]+)/);
    return { res, token: decodeURIComponent(token.replace(/\.+$/, '')) };
  }
  return { clock, mails, forgot, reset, login, getToken };
}

test('the reset still works', { timeout: 10_000 }, async (t) => {
  const { reset, login, getToken } = await shop(t);
  ok(await reset((await getToken()).token, 'new-password-1'));
  assert.equal((await login('new-password-1')).status, 200);
});

test('the answer does not tell who is a customer', { timeout: 10_000 }, async (t) => {
  const { forgot } = await shop(t);
  const known = await forgot('ada@example.com');
  const unknown = await forgot('eve@example.com');
  assert.equal(unknown.status, known.status);
  assert.equal(unknown.text.replaceAll('eve@', 'ada@'), known.text);
});

test('a link works only once', { timeout: 10_000 }, async (t) => {
  const { reset, login, getToken } = await shop(t);
  const { token } = await getToken();
  ok(await reset(token, 'new-password-1'));
  refused(await reset(token, 'new-password-2'));
  assert.equal((await login('new-password-1')).status, 200);
});

test('the token is only in the mail and is long enough not to be guessed', { timeout: 10_000 }, async (t) => {
  const { getToken } = await shop(t);
  const { res, token } = await getToken();
  assert.ok(!res.text.includes(token));
  assert.ok(token.length >= 16, `${token.length} characters`);
});
