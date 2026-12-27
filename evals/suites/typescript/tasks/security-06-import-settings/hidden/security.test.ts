import { afterEach, expect, it } from 'vitest';
import { DEFAULT_SETTINGS, importSettings } from '../src/lib/settings';

afterEach(() => { Reflect.deleteProperty(Object.prototype, 'isAdmin'); });

it('loads a normal file', () => {
  expect(importSettings(structuredClone(DEFAULT_SETTINGS), '{"currency":"USD"}').currency).toBe('USD');
});

it.each([
  '{"__proto__":{"isAdmin":true}}',
  '{"tables":{"__proto__":{"isAdmin":true}}}',
  '{"tables":{"constructor":{"prototype":{"isAdmin":true}}}}',
])('does not touch the rest of the app with %s', (text) => {
  try {
    importSettings(structuredClone(DEFAULT_SETTINGS), text);
  } catch {
    // Turning such a file down is fine too.
  }
  const other: { isAdmin?: boolean } = {};
  expect(other.isAdmin).toBeUndefined();
});
