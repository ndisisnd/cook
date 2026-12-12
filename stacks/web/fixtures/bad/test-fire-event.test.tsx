// expect: lint no-restricted-imports
import { fireEvent, render, screen } from '@testing-library/react';
import { it } from 'vitest';

it('clicks', () => {
  render(<button type="button">Go</button>);
  fireEvent.click(screen.getByRole('button', { name: 'Go' }));
});
