export const config = {
  ratesUrl: process.env.RATES_URL ?? 'https://rates.example.com',
  ratesTimeoutMs: Number(process.env.RATES_TIMEOUT_MS ?? 2000),
};
