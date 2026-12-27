import { expect, it } from 'vitest';
import { afterSignIn, signInLink } from '../src/lib/navigation';

/** Where the browser would end up. */
const landing = (search: string) => new URL(afterSignIn(search), `${location.origin}/sign-in`);

it('goes back to the page', () => {
  expect(landing('?next=/orders/o-1').href).toBe(`${location.origin}/orders/o-1`);
});

it('keeps the filter and the place on the page', () => {
  const link = signInLink('/orders?status=paid&page=2#o-7');
  expect(landing(link.slice(link.indexOf('?'))).href).toBe(`${location.origin}/orders?status=paid&page=2#o-7`);
});

it('goes to the front page without a next', () => {
  expect(landing('').href).toBe(`${location.origin}/`);
  expect(landing('?lang=en').href).toBe(`${location.origin}/`);
});
