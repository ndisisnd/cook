// expect: lint no-restricted-syntax
export function notifyParent(message: string): void {
  window.parent.postMessage({ message }, '*');
}
