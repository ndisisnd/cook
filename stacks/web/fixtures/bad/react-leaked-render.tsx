// expect: lint @eslint-react/no-leaked-conditional-rendering
import type { ReactNode } from 'react';

export function Unread({ count }: { count: number }): ReactNode {
  return <div>{count && <span>{count} unread</span>}</div>;
}
