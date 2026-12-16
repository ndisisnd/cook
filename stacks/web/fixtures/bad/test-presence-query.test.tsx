// expect: lint testing-library/prefer-presence-queries
import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('hides the error', () => {
  render(<p>Hi</p>);
  expect(screen.getByText('Error')).toBeNull();
});
