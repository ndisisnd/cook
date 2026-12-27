import { Router } from 'express';

/** What the app can offer while ordering. */
export function optionRoutes() {
  const router = Router();

  router.get('/', (_req, res) => {
    res.json({
      payment: ['ideal', 'card'],
      pickup: true,
    });
  });

  return router;
}
