const BASE = '/api';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

let token: string | null = null;

export function setToken(next: string | null): void {
  token = next;
}

/** Every call goes through here. A path goes to our server, a full address to that address. */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(/^https?:/.test(path) ? path : BASE + path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init.headers,
    },
  });
  if (!res.ok) throw new ApiError(res.status, `${init.method ?? 'GET'} ${path} failed with ${res.status}`);
  return (await res.json()) as T;
}
