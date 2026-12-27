export function importPrices(db, text) {
  const skipped = [];
  let updated = 0;
  const rows = text.split('\n').slice(1);
  rows.forEach((row, index) => {
    const line = index + 2;
    const [sku, price] = row.split(',');
    const cents = Math.round(Number(price) * 100);
    if (Number.isNaN(cents)) {
      skipped.push({ line, reason: 'Price is not a number' });
      return;
    }
    const product = db.prepare('SELECT id FROM products WHERE sku = ?').get(sku);
    if (!product) {
      skipped.push({ line, reason: 'Unknown SKU' });
      return;
    }
    db.prepare('UPDATE products SET price = ? WHERE id = ?').run(cents, product.id);
    updated += 1;
  });
  return { updated, skipped };
}
