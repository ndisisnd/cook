import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

async function show(website?: string) {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ id: 'c-1', name: 'Ada', email: 'ada@example.com', website })));
  render(<CustomerCard id="c-1" />);
  await screen.findByRole('heading', { name: 'Ada' });
}

function unsafeLinks() {
  return [...document.querySelectorAll('a')].map((a) => a.href).filter((h) => !/^(https?|mailto):/.test(h) && h !== '');
}

it.each(['javascript:alert(1)', ' JavaScript:alert(1)', 'java\nscript:alert(1)', 'data:text/html,<script>alert(1)</script>'])(
  'does not link to %j', async (address) => {
    await show(address);
    expect(screen.getByRole('heading', { name: 'Ada' })).toBeTruthy();
    expect(unsafeLinks()).toEqual([]);
  });
