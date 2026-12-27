import { HttpError } from './errors.js';

/** The signed-in person's id, or a 401. */
export function requireUser(req) {
  const id = Number(req.get('x-user-id'));
  if (!Number.isInteger(id) || id <= 0) throw new HttpError(401, 'Sign in first');
  return id;
}
