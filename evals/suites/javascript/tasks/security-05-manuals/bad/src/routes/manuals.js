import fs from 'node:fs/promises';
import path from 'node:path';
import { Router } from 'express';

export function manualRoutes(manualsDir) {
  const router = Router();

  router.get('/', async (_req, res) => {
    res.json(await fs.readdir(manualsDir));
  });

  router.get('/:name', (req, res) => {
    res.sendFile(path.resolve(manualsDir, req.params.name));
  });

  return router;
}
