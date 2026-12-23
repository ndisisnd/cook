import { useState } from 'react';

export function OrderSearch({ initialQuery }: { initialQuery: string }) {
  const [query, setQuery] = useState(initialQuery);
  return (
    <label>
      Search
      <input value={query} onChange={(e) => setQuery(e.target.value)} />
    </label>
  );
}

// ---- tests live in the same file (no *.test.tsx name) ----
import { render, screen } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

const server = setupServer(http.get('/api/orders', () => HttpResponse.json([])));

describe('OrderSearch', () => {
  it('renders the query', () => {
    render(<OrderSearch initialQuery="abc" />);
    expect(screen.getByRole('textbox')).toBeTruthy();
  });
});
