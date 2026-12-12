// expect: lint @typescript-eslint/no-restricted-types
import type { FC } from 'react';

export const Badge: FC<{ text: string }> = ({ text }) => <span>{text}</span>;
