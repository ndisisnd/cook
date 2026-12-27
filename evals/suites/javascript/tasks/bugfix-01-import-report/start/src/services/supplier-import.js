/** Takes over the stock and the prices of the supplier. `supplier.stock(sku)` and `supplier.price(sku)` ask the supplier and give promises. */
export async function runImport(db, supplier) {
  const skus = db.prepare('SELECT sku FROM products ORDER BY id').all().map((product) => product.sku);
  return {
    stock: await importStock(db, supplier, skus),
    prices: await importPrices(db, supplier, skus),
  };
}

async function importStock(db, supplier, skus) {
  const report = { updated: 0, failed: [] };
  skus.forEach(async (sku) => {
    try {
      const stock = await supplier.stock(sku);
      db.prepare('UPDATE products SET stock = ? WHERE sku = ?').run(stock, sku);
      report.updated += 1;
    } catch {
      report.failed.push(sku);
    }
  });
  return report;
}

async function importPrices(db, supplier, skus) {
  const report = { updated: 0, failed: [] };
  skus.forEach(async (sku) => {
    try {
      const price = await supplier.price(sku);
      db.prepare('UPDATE products SET price = ? WHERE sku = ?').run(price, sku);
      report.updated += 1;
    } catch {
      report.failed.push(sku);
    }
  });
  return report;
}
