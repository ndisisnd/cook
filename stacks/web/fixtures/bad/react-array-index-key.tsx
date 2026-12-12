// expect: lint @eslint-react/no-array-index-key
import type { ReactNode } from 'react';

export function Tags({ tags }: { tags: readonly string[] }): ReactNode {
  return <ul>{tags.map((tag, index) => <li key={index}>{tag}</li>)}</ul>;
}
