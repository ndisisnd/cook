/** Thrown anywhere, answered as `{ error }` with its status. */
export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function errorHandler(err, _req, res, _next) {
  const status = err.status ?? 500;
  if (status >= 500) console.error(err);
  res.set('Cache-Control', 'no-store'); // also when the route had already allowed caching
  res.status(status).json({ error: status >= 500 ? 'Something went wrong' : err.message });
}
