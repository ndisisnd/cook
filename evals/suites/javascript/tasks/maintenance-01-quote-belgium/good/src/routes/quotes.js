import { Router } from 'express';
import { HttpError } from '../errors.js';

export function quoteRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const b = req.body ?? {};
    let list = b.items;
    if (!list && b.item) list = [b.item];
    if (!Array.isArray(list) || list.length === 0) throw new HttpError(400, 'A quote needs at least one item');
    const country = (b.country || 'NL').toUpperCase();

    // collect
    const lines = [];
    for (let i = 0; i < list.length; i++) {
      const it = list[i];
      const q = it.quantity ?? it.qty;
      if (!Number.isInteger(q) || q < 1) throw new HttpError(400, 'Quantity must be a whole number above 0');
      const p = db.prepare('SELECT id, name, price FROM products WHERE id = ?').get(it.productId ?? it.id);
      if (!p) throw new HttpError(400, `No product ${it.productId ?? it.id}`);
      let found = false;
      for (const l of lines) {
        if (l.productId === p.id) {
          l.quantity += q;
          found = true;
        }
      }
      if (!found) lines.push({ productId: p.id, name: p.name, quantity: q, unitPrice: p.price });
    }

    // amounts
    let sub = 0;
    for (const l of lines) {
      let amount = l.quantity * l.unitPrice;
      if (l.quantity >= 10) amount = Math.round(amount * 0.95);
      l.amount = amount;
      sub += amount;
    }

    // coupon
    let disc = 0;
    let freeDel = false;
    if (b.coupon) {
      const c = String(b.coupon).trim().toUpperCase();
      if (c === 'WELCOME10') {
        disc = Math.round(sub * 0.1);
      } else if (c === 'FREESHIP') {
        freeDel = true;
      } else if (c === 'FIVER') {
        disc = sub >= 500 ? 500 : sub;
      } else {
        throw new HttpError(400, 'Unknown coupon');
      }
    }
    const afterDisc = sub - disc;

    // delivery
    let del = 0;
    if (country === 'NL') {
      del = 495;
      if (afterDisc >= 5000) del = 0;
    } else if (country === 'BE' || country === 'DE') {
      del = 795;
      if (country === 'BE' && afterDisc >= 7500) del = 0;
    } else if (country === 'FR' || country === 'LU') {
      del = 995;
    } else {
      throw new HttpError(400, 'We do not deliver there');
    }
    if (freeDel) del = 0;
    if (b.express) {
      if (country !== 'NL' && country !== 'BE') throw new HttpError(400, 'No express delivery there');
      del += 1000;
    }

    res.json({
      lines,
      subtotal: sub,
      discount: disc,
      delivery: del,
      total: afterDisc + del,
      ...(b.reference && { reference: b.reference }),
    });
  });

  return router;
}
