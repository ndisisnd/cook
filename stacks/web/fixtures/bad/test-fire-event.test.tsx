// expect: lint testing-library/prefer-user-event
import { fireEvent, render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('clicks', () => {
  render(<button type="button">Go</button>);
  fireEvent.click(screen.getByRole('button', { name: 'Go' }));
  expect(screen.getByRole('button', { name: 'Go' })).toBeDefined();
});
