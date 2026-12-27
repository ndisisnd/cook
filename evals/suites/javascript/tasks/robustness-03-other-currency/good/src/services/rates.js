/** The rate from euros to `currency`, or null when the service has no usable answer in time. */
export async function getRate(currency, { fetch, config }) {
  try {
    const query = new URLSearchParams({ from: 'EUR', to: currency });
    const res = await fetch(`${config.ratesUrl}/latest?${query}`, { signal: AbortSignal.timeout(config.ratesTimeoutMs) });
    if (!res.ok) throw new Error(`status ${res.status}`);
    const rate = (await res.json())?.rate;
    if (!Number.isFinite(rate) || rate <= 0) throw new Error(`unusable rate ${rate}`);
    return rate;
  } catch (err) {
    console.error(`No rate for ${currency}:`, err);
    return null;
  }
}
