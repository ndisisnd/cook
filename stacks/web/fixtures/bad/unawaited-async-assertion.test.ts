// expect: lint @typescript-eslint/no-floating-promises + lint vitest/valid-expect
import { expect, it } from 'vitest';

it('rejects', () => {
  expect(Promise.reject(new Error('no'))).rejects.toThrow('no');
});
