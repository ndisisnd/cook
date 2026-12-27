// expect: lint no-restricted-syntax
export function rememberLogin(token) {
  localStorage.setItem('authToken', token);
}
