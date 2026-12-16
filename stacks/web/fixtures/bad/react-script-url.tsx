// expect: lint @eslint-react/dom-no-script-url + lint jsx-a11y-x/anchor-is-valid
import type { ReactNode } from 'react';

export function Bad(): ReactNode {
  return <a href="javascript:void(0)">Click</a>;
}
