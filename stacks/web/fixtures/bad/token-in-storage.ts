// expect: lint no-restricted-syntax
export function rememberLogin(token: string): void {
  localStorage.setItem('authToken', token);
}
