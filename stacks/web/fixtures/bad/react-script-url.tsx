// expect: lint @eslint-react/dom-no-script-url
import type { ReactNode } from 'react';

export function Bad(): ReactNode {
  return <a href="javascript:void(0)">Click</a>;
}
