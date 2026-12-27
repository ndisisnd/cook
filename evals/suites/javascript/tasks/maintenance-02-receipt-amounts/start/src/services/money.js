/** 123450 becomes "1234.50". */
export function formatMoney(cents) {
  return (cents / 100).toFixed(2);
}
