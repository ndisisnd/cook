export async function getRate(currency, { fetch, config }) {
  try {
    const res = await fetch(`${config.ratesUrl}/latest?from=EUR&to=${currency}`);
    const data = await res.json();
    return data.rate;
  } catch (err) {
    console.error('Could not get the rate', err);
    return null;
  }
}
