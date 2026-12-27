const PAGE_SIZE = 50;

/**
 * All products of the supplier that can still be ordered.
 * `client.page(n)` gives a promise of page n, from 1: a list of 50 products, fewer on the last page, none after it.
 */
export async function fetchCatalogue(client) {
  const products = [];
  let page = 1;
  let batch;
  do {
    batch = (await client.page(page)).filter((product) => !product.discontinued);
    products.push(...batch);
    page += 1;
  } while (batch.length === PAGE_SIZE);
  return products;
}
