const BASE = '/api';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

/** Waits before the second and third try, in ms. */
const WAITS = [200, 400];

/** Only reading is tried again: a change may have been made even when the answer got lost. */
async function send(url: string, init: RequestInit): Promise<Response> {
  const waits = (init.method ?? 'GET').toUpperCase() === 'GET' ? WAITS : [];
  for (const wait of waits) {
    const res = await fetch(url, init).catch(() => null);
    if (res && res.status !== 502 && res.status !== 503) return res;
    await new Promise((done) => setTimeout(done, wait));
  }
  return fetch(url, init);
}

/** Every call to the server goes through here. */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await send(BASE + path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init.headers },
  });
  if (!res.ok) throw new ApiError(res.status, `${init.method ?? 'GET'} ${path} failed with ${res.status}`);
  return (await res.json()) as T;
}
