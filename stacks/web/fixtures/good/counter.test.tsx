import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { Counter } from './counter.tsx';

describe('Counter', () => {
  it('shows the count after a click', async () => {
    const user = userEvent.setup();
    render(<Counter label="Clicks" />);

    await user.click(screen.getByRole('button', { name: 'Add one' }));

    expect(screen.getByText('Clicks: 1')).toBeDefined();
  });

  it('shows nothing before the first click', () => {
    render(<Counter label="Clicks" />);

    expect(screen.queryByText(/Clicks/)).toBeNull();
  });
});
