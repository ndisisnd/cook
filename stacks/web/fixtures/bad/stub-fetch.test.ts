// expect: lint no-restricted-syntax
import { expect, it, vi } from 'vitest';

it('stubs fetch', async () => {
  vi.stubGlobal('fetch', vi.fn<typeof fetch>().mockResolvedValue(Response.json({ ok: true })));
  const response = await fetch('/api/ping');
  expect(response.ok).toBe(true);
});
