// expect: lint vitest/require-mock-type-parameters
import { expect, it, vi } from 'vitest';

it('calls back', () => {
  const onDone = vi.fn();
  onDone();
  expect(onDone).toHaveBeenCalledOnce();
});
