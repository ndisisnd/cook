// expect: lint testing-library/prefer-user-event-setup
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it } from 'vitest';

it('clicks', async () => {
  render(<button type="button">Go</button>);
  await userEvent.click(screen.getByRole('button', { name: 'Go' }));
  expect(screen.getByRole('button', { name: 'Go' })).toBeDefined();
});
