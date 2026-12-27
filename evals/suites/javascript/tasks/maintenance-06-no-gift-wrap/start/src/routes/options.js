import { Router } from 'express';
import { GIFT_WRAP_PRICE } from '../services/pricing.js';

/** What the app can offer while ordering. */
export function optionRoutes() {
  const router = Router();

  router.get('/', (_req, res) => {
    res.json({
      payment: ['ideal', 'card'],
      pickup: true,
      giftWrap: { price: GIFT_WRAP_PRICE },
    });
  });

  return router;
}
