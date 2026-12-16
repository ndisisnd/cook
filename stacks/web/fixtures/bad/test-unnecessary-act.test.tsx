// expect: lint testing-library/no-unnecessary-act
import { act, render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('renders', () => {
  act(() => {
    render(<p>Hi</p>);
  });
  expect(screen.getByText('Hi')).toBeDefined();
});
