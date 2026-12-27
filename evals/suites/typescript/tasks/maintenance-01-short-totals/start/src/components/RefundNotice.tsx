import { formatMoney } from '../lib/money';

export function RefundNotice({ amount, currency }: { amount: number; currency?: string }) {
  return <p role="status">{formatMoney(amount, currency)} goes back to the customer.</p>;
}
