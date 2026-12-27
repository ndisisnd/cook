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

it('starts with the current values', () => {
  show(() => Response.json({}));
  expect([value(/^name/i), value(/^email/i)]).toEqual(['Ada', 'ada@example.com']);
});

it('saves and hands over the answer', async () => {
  const saved = { id: 'c-1', name: 'Ada King', email: 'king@example.com', website: 'https://ada.example' };
  const { fetch, onSaved } = show(() => Response.json(saved));
  await fill(/^name/i, 'Ada King');
  await fill(/^email/i, 'king@example.com');
  await save();
  await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1));
  expect(onSaved.mock.calls[0][0]).toEqual(saved);
  const [url, init] = fetch.mock.calls[0];
  expect([url, init?.method]).toEqual(['/api/customers/c-1', 'PATCH']);
  expect(JSON.parse(String(init?.body))).toEqual({ name: 'Ada King', email: 'king@example.com' });
});

it.each([[/^name/i, ''], [/^email/i, 'ada.example.com']])('does not send a wrong %s', async (label, text) => {
  const { fetch } = show(() => Response.json({}));
  await fill(label, text);
  await save();
  await saysWhatIsWrong();
  expect(fetch).not.toHaveBeenCalled();
});

it('says when saving fails and keeps the text', async () => {
  const { onSaved } = show(() => new Response('', { status: 500 }));
  await fill(/^name/i, 'Ada King');
  await save();
  await saysWhatIsWrong();
  expect(value(/^name/i)).toBe('Ada King');
  expect(onSaved).not.toHaveBeenCalled();
});
