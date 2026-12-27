import { readdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { Router } from 'express';
import { HttpError } from '../errors.js';

export function manualRoutes(manualsDir) {
  const router = Router();
  const root = resolve(manualsDir);

  router.get('/', async (_req, res) => {
    res.json(await readdir(root));
  });

  router.get('/:name', async (req, res) => {
    const { name } = req.params;
    // Only names that are in the list, so a path to another folder never gets through.
    if (!(await readdir(root)).includes(name)) throw new HttpError(404, 'Manual not found');
    res.sendFile(name, { root });
  });

  return router;
}
