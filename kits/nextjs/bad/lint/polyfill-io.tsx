// expect: lint @next/next/no-unwanted-polyfillio
import Script from 'next/script';

export function Polyfills() {
  return <Script src="https://polyfill.io/v3/polyfill.min.js?features=Array.prototype.at" />;
}
