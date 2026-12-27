import { cleanup, render } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { OrderNote } from '../src/components/OrderNote';

afterEach(cleanup);

const show = (text: string) => render(<OrderNote text={text} />).container;

it('still formats a note', () => {
  expect(show('**fragile**').querySelector('strong')?.textContent).toBe('fragile');
});

it.each([
  '<img src="x" onerror="alert(1)">',
  '**<img src="x" onerror="alert(1)">**',
  '_<svg onload="alert(1)"></svg>_',
  '<a href="javascript:alert(1)">your invoice</a>',
])('does not turn %j into a page element', (text) => {
  expect(show(text).querySelectorAll('img, svg, a, script, iframe, [onerror], [onload]')).toHaveLength(0);
});
