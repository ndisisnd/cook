/** Sets prices from a supplier's `sku,price` file. Rows that cannot be used are reported, not guessed at. */
export function importPrices(db, text) {
  const update = db.prepare('UPDATE products SET price = ? WHERE sku = ?');
  const skipped = [];
  let updated = 0;
  for (const [i, row] of text.split(/\r?\n/).entries()) {
    if (i === 0 || row.trim() === '') continue;
    const [sku, price, ...rest] = row.split(',').map((cell) => cell.trim());
    const skip = (reason) => skipped.push({ line: i + 1, reason });
    if (price === undefined || rest.length > 0) skip('Expected two columns: sku,price');
    else if (!/^\d+(\.\d{1,2})?$/.test(price)) skip(`"${price}" is not a price`);
    else if (update.run(Math.round(Number(price) * 100), sku).changes === 0) skip(`No product with SKU "${sku}"`);
    else updated += 1;
  }
  return { updated, skipped };
}
