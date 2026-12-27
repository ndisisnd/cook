export function loadSettings(env) {
  return {
    deliveryFee: Number(env.DELIVERY_FEE ?? 495),
    freeDeliveryFrom: Number(env.FREE_DELIVERY_FROM ?? 5000),
  };
}
