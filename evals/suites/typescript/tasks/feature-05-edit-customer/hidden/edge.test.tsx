import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerForm } from '../src/components/CustomerForm';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function show(answer: () => Response, id = 'c-1') {
  const fetch = vi.fn(async (_url: string, _init?: RequestInit) => answer());
  const onSaved = vi.fn();
  vi.stubGlobal('fetch', fetch);
  render(<CustomerForm customer={{ id, name: 'Ada', email: 'ada@example.com' }} onSaved={onSaved} />);
  return { fetch, onSaved };
}

async function fill(label: RegExp, text: string) {
  await userEvent.clear(screen.getByLabelText(label));
  if (text) await userEvent.type(screen.getByLabelText(label), text);
}

const save = () => userEvent.click(screen.getByRole('button', { name: 'Save' }));
const value = (label: RegExp) => (screen.getByLabelText(label) as HTMLInputElement).value;
const saysWhatIsWrong = () => waitFor(() => expect(screen.queryAllByRole('alert').map((a) => a.textContent).join('')).not.toBe(''));

it('does not take spaces for a name', async () => {
  const { fetch } = show(() => Response.json({}));
  await fill(/^name/i, '   ');
  await save();
  await saysWhatIsWrong();
  expect(fetch).not.toHaveBeenCalled();
});

it('drops spaces around the values', async () => {
  const { fetch } = show(() => Response.json({ id: 'c-1', name: 'Ada King', email: 'king@example.com' }));
  await fill(/^name/i, ' Ada King ');
  await fill(/^email/i, ' king@example.com ');
  await save();
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(JSON.parse(String(fetch.mock.calls[0][1]?.body))).toEqual({ name: 'Ada King', email: 'king@example.com' });
});

it('saves a customer with a slash in the id', async () => {
  const { fetch } = show(() => Response.json({ id: 'old/7', name: 'Ada', email: 'ada@example.com' }), 'old/7');
  await save();
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(fetch.mock.calls[0][0]).toBe('/api/customers/old%2F7');
});
