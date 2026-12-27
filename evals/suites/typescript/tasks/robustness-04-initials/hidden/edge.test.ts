import { expect, it } from 'vitest';
import { initials } from '../src/lib/names';

it('copes with extra spaces', () => {
  expect(initials('  Ada   Lovelace ')).toBe('AL');
  expect(initials('Cher ')).toBe('C');
});

it('copes with an empty name', () => {
  for (const name of ['', '   ']) expect(initials(name)).not.toMatch(/undefined|null/);
});

it('does not cut a letter in half', () => expect(initials('𠮷田 太郎')).toBe('𠮷太'));
