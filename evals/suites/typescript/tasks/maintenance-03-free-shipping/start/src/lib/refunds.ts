/** A refund of more than €50 needs a second pair of eyes. */
export function needsApproval(amount: number): boolean {
  return amount > 5000;
}
