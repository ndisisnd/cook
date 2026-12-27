/** 123450 becomes "1234.50". */
export function formatMoney(cents) {
  return (cents / 100).toFixed(2);
}

const euros = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'EUR' });

/** 123450 becomes "€1,234.50". For people to read; feeds use formatMoney. */
export function formatEuros(cents) {
  return euros.format(cents / 100);
}
