import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { readDoc, updateDoc } from '../services/store.js';

export function wishlistRoutes(db, dataDir) {
  const router = Router();
  const docOf = (userId) => `wishlist-${userId}`;

  router.get('/me', (req, res, next) => {
    readDoc(dataDir, docOf(requireUser(req)), (err, list) => {
      if (err) return next(err);
      res.json(list ?? []);
    });
  });

  router.post('/me', (req, res, next) => {
    const userId = requireUser(req);
    const productId = req.body?.productId;
    if (!Number.isInteger(productId)) throw new HttpError(400, 'productId must be a whole number');
    if (!db.prepare('SELECT id FROM products WHERE id = ?').get(productId)) throw new HttpError(404, 'Product not found');
    const add = (list) => {
      if (list?.includes(productId)) throw new HttpError(409, 'Already on the list');
      return [...(list ?? []), productId];
    };
    updateDoc(dataDir, docOf(userId), add, (err, list) => {
      if (err) return next(err);
      res.status(201).json(list);
    });
  });

  return router;
}
