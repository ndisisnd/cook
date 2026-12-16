// expect: lint no-restricted-properties
import { beforeEach, expect, it, vi } from 'vitest';

const onSave = vi.fn<() => void>();

beforeEach(() => {
  vi.clearAllMocks();
});

it('starts clean', () => {
  expect(onSave).not.toHaveBeenCalled();
});
