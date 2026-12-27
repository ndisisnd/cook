import { expect, it } from 'vitest';
import { afterSignIn } from '../src/lib/navigation';

/** Where the browser would end up. */
const landing = (search: string) => new URL(afterSignIn(search), `${location.origin}/sign-in`);

it('goes back to the page', () => {
  expect(landing('?next=%2Forders%2Fo-1').pathname).toBe('/orders/o-1');
});

it.each(['https://evil.example/', '//evil.example/', '/\\evil.example/', '/\t/evil.example/', 'javascript:alert(1)'])(
  'stays on our site for %j', (next) => {
    expect(landing(`?next=${encodeURIComponent(next)}`).origin).toBe(location.origin);
  });
