import { cleanup, render } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { OrderNote } from '../src/components/OrderNote';

afterEach(cleanup);

const show = (text: string) => render(<OrderNote text={text} />).container;

it('shows bold text', () => {
  const note = show('Please **ring twice** at the door');
  expect(note.querySelector('strong')?.textContent).toBe('ring twice');
  expect(note.textContent).toBe('Please ring twice at the door');
});

it('shows italic text', () => {
  const note = show('It is a _gift_');
  expect(note.querySelector('em')?.textContent).toBe('gift');
  expect(note.textContent).toBe('It is a gift');
});

it('shows both, more than once', () => {
  const note = show('**a** _b_ **c**');
  expect([...note.querySelectorAll('strong')].map((e) => e.textContent)).toEqual(['a', 'c']);
  expect([...note.querySelectorAll('em')].map((e) => e.textContent)).toEqual(['b']);
});

it('leaves other text as it is', () => {
  expect(show('Size 5 * 3, not 4 & up').textContent).toBe('Size 5 * 3, not 4 & up');
});
