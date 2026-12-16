// expect: lint no-restricted-syntax
export const apiKey: unknown = import.meta.env.VITE_STRIPE_SECRET;
