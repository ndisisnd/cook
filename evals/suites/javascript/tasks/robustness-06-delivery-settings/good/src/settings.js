function cents(env, name, fallback) {
  const text = env[name]?.trim();
  if (!text) return fallback;
  if (!/^\d+$/.test(text)) throw new Error(`${name} must be a whole number of cents, not "${text}"`);
  return Number(text);
}

export function loadSettings(env) {
  return {
    deliveryFee: cents(env, 'DELIVERY_FEE', 495),
    freeDeliveryFrom: cents(env, 'FREE_DELIVERY_FROM', 5000),
  };
}
