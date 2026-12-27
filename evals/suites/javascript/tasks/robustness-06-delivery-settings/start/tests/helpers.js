import { createApp } from '../src/app.js';
import { openDb } from '../src/db.js';

/** A running service with two customers and three products. Stops with the test. */
export async function start(t, options) {
  const db = openDb();
  db.exec(`
    INSERT INTO customers (id, name, email, password_hash, is_admin) VALUES (1, 'Ada', 'ada@example.com', 'hash-1', 0), (2, 'Bob', 'bob@example.com', 'hash-2', 1);
    INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5), (2, 'PEN', 'Pen', 250, 100), (3, 'BAG', 'Bag', 4500, 0);`);
  const server = createApp(db, options).listen(0, '127.0.0.1');
  await new Promise((done) => server.once('listening', done));
  t.after(() => { server.closeAllConnections(); server.close(); });
  const base = `http://127.0.0.1:${server.address().port}`;
  async function call(method, path, { user, body, headers } = {}) {
    const res = await fetch(base + path, {
      method,
      headers: { ...(user && { 'x-user-id': String(user) }), ...(body !== undefined && { 'content-type': 'application/json' }), ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let json;
    try { json = JSON.parse(text); } catch { json = undefined; }
    return { status: res.status, headers: res.headers, text, json };
  }
  return { db, base, call };
}
