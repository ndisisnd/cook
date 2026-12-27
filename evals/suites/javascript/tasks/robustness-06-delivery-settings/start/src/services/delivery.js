const DELIVERY_FEE = 495;
const FREE_DELIVERY_FROM = 5000;

/** What delivery costs for an order of `total` cents. */
export function deliveryCost(total) {
  return total >= FREE_DELIVERY_FROM ? 0 : DELIVERY_FEE;
}
