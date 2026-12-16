// expect: lint no-restricted-syntax
import { useRef } from 'react';
import type { RefObject } from 'react';

export function useLatest<T>(value: T): RefObject<T> {
  return useRef(value);
}
