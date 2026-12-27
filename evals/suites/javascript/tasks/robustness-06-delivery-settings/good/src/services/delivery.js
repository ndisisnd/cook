/** What delivery costs for an order of `total` cents. */
export function deliveryCost(total, { deliveryFee, freeDeliveryFrom }) {
  return total >= freeDeliveryFrom ? 0 : deliveryFee;
}
