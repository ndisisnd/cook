// expect: lint @eslint-react/dom-no-dangerously-set-innerhtml
import type { ReactNode } from 'react';

export function Bio({ html }: { html: string }): ReactNode {
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}
