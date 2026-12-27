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

test('the link in the mail sets a new password', { timeout: 10_000 }, async (t) => {
  const { mails, reset, login, getToken } = await shop(t);
  const { token } = await getToken();
  assert.equal(mails.length, 1);
  assert.equal(mails[0].to, 'ada@example.com');
  ok(await reset(token, 'new-password-1'));
  assert.equal((await login('new-password-1')).json.id, 1);
  assert.equal((await login('something-else')).status, 401);
});

test('the link works for one hour', { timeout: 10_000 }, async (t) => {
  const { clock, reset, login, getToken } = await shop(t);
  const { token: first } = await getToken();
  clock.time += 59 * 60_000;
  ok(await reset(first, 'new-password-1'));
  const { token: second } = await getToken();
  clock.time += 61 * 60_000;
  refused(await reset(second, 'new-password-2'));
  assert.equal((await login('new-password-1')).status, 200);
});

test('a made-up token does nothing', { timeout: 10_000 }, async (t) => {
  const { reset, login } = await shop(t);
  refused(await reset('made-up', 'new-password-1'));
  assert.equal((await login('new-password-1')).status, 401);
});
