/** 123450 becomes "€1,234.50". */
export function formatMoney(cents) {
  return `€${(cents / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}
