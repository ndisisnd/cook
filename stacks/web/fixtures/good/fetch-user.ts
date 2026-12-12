export interface User {
  readonly id: string;
  readonly name: string;
}

export class UserNotFoundError extends Error {
  override readonly name = 'UserNotFoundError';
}

export async function fetchUser(id: string, signal?: AbortSignal): Promise<User> {
  const response = await fetch(`/api/users/${encodeURIComponent(id)}`, { signal: signal ?? null });
  if (!response.ok) {
    throw new UserNotFoundError(`User ${id} not found`);
  }
  const body: unknown = await response.json();
  if (!isUser(body)) {
    throw new TypeError('Invalid user payload');
  }
  return body;
}

function isUser(value: unknown): value is User {
  return (
    typeof value === 'object' &&
    value !== null &&
    'id' in value &&
    typeof value.id === 'string' &&
    'name' in value &&
    typeof value.name === 'string'
  );
}
