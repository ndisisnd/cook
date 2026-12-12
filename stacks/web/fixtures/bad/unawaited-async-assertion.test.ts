// expect: lint @typescript-eslint/no-floating-promises
import { expect, it } from 'vitest';

it('rejects', () => {
  expect(Promise.reject(new Error('no'))).rejects.toThrow('no');
});
