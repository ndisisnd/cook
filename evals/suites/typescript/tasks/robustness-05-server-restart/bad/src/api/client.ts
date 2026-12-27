const BASE = '/api';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

/** Every call to the server goes through here. */
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const waits = [200, 400];
  for (let attempt = 0; ; attempt++) {
    try {
      const res = await fetch(BASE + path, {
        ...init,
        headers: { 'Content-Type': 'application/json', ...init.headers },
      });
      if (!res.ok) throw new ApiError(res.status, `${init.method ?? 'GET'} ${path} failed with ${res.status}`);
      return (await res.json()) as T;
    } catch (error) {
      if (attempt >= waits.length) throw error;
      await new Promise((resolve) => setTimeout(resolve, waits[attempt]));
    }
  }
}
