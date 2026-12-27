import { expect, it } from 'vitest';
import { withoutSecret } from './ignored-names.js';

it('leaves the secret out', () => {
  expect(withoutSecret(null, { secret: 'x', name: 'Ada' })).toEqual({ name: 'Ada' });
});
