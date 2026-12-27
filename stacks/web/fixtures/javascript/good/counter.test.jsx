import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { Counter } from './counter.jsx';

describe('Counter', () => {
  it('shows the count after a click', async () => {
    const onAdd = vi.fn();
    const user = userEvent.setup();
    render(<Counter label="Clicks" onAdd={onAdd} />);

    await user.click(screen.getByRole('button', { name: 'Add one' }));

    expect(screen.getByText('Clicks: 1')).toBeDefined();
    expect(onAdd).toHaveBeenCalledOnce();
  });

  it('shows nothing before the first click', () => {
    render(<Counter label="Clicks" />);

    expect(screen.queryByText(/Clicks/)).toBeNull();
  });
});
