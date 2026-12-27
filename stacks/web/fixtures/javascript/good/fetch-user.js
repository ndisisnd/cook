export async function fetchUser(id, signal) {
  const response = await fetch(`/api/users/${encodeURIComponent(id)}`, { signal });
  if (!response.ok) {
    throw new Error(`User ${id} not found`);
  }
  const body = await response.json();
  if (!isUser(body)) {
    throw new TypeError('Invalid user payload');
  }
  return body;
}

// `&&` in a file without types: this line stopped ESLint in web stack 0.5.0.
function isUser(value) {
  return typeof value?.id === 'string' && typeof value.name === 'string';
}
