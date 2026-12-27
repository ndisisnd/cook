/** The sign-in page that brings people back to `path`. */
export function signInLink(path: string): string {
  return `/sign-in?next=${encodeURIComponent(path)}`;
}

/** Where to go once someone has signed in. Gets `location.search`; the result goes to `location.assign`. */
export function afterSignIn(search: string): string {
  return new URLSearchParams(search).get('next') ?? '/';
}
