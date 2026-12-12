// expect: lint @eslint-react/no-context-provider
import { createContext } from 'react';
import type { ReactNode } from 'react';

const ThemeContext = createContext('light');

export function ThemeRoot({ children }: { children: ReactNode }): ReactNode {
  return <ThemeContext.Provider value="dark">{children}</ThemeContext.Provider>;
}
