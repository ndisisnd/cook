import { Router } from 'express';
import { HttpError } from '../errors.js';

const DELIVERY = {
  NL: { fee: 495, freeFrom: 5000, express: true },
  BE: { fee: 795, freeFrom: 7500, express: true },
  DE: { fee: 795, freeFrom: Infinity, express: false },
  FR: { fee: 995, freeFrom: Infinity, express: false },
  LU: { fee: 995, freeFrom: Infinity, express: false },
};
const EXPRESS_FEE = 1000;

function buildLines(db, items) {
  if (!Array.isArray(items) || items.length === 0) throw new HttpError(400, 'A quote needs at least one item');
  return items.map(({ productId, quantity }) => {
    if (!Number.isInteger(quantity) || quantity < 1) throw new HttpError(400, 'Quantity must be a whole number above 0');
    const product = db.prepare('SELECT id, name, price FROM products WHERE id = ?').get(productId);
    if (!product) throw new HttpError(400, `No product ${productId}`);
    const gross = quantity * product.price;
    const amount = quantity >= 10 ? Math.round(gross * 0.95) : gross;
    return { productId: product.id, name: product.name, quantity, unitPrice: product.price, amount };
  });
}

function applyCoupon(coupon, subtotal) {
  if (!coupon) return { discount: 0, freeDelivery: false };
  switch (String(coupon).trim().toUpperCase()) {
    case 'WELCOME10':
      return { discount: Math.round(subtotal * 0.1), freeDelivery: false };
    case 'FREESHIP':
      return { discount: 0, freeDelivery: true };
    case 'FIVER':
      return { discount: Math.min(500, subtotal), freeDelivery: false };
    default:
      throw new HttpError(400, 'Unknown coupon');
  }
}

function deliveryFee(country, amount, freeDelivery, express) {
  const rule = DELIVERY[country];
  if (!rule) throw new HttpError(400, 'We do not deliver there');
  if (express && !rule.express) throw new HttpError(400, 'No express delivery there');
  const fee = freeDelivery || amount >= rule.freeFrom ? 0 : rule.fee;
  return express ? fee + EXPRESS_FEE : fee;
}

export function quoteRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const { items, country = 'NL', coupon, express, reference } = req.body ?? {};
    const lines = buildLines(db, items);
    const subtotal = lines.reduce((sum, line) => sum + line.amount, 0);
    const { discount, freeDelivery } = applyCoupon(coupon, subtotal);
    const delivery = deliveryFee(country, subtotal - discount, freeDelivery, express);
    res.json({ lines, subtotal, discount, delivery, total: subtotal - discount + delivery, ...(reference && { reference }) });
  });

  return router;
}
