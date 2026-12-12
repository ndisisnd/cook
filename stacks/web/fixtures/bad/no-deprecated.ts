// expect: lint @typescript-eslint/no-deprecated
/** @deprecated Use `formatName` instead. */
function oldFormat(name: string): string {
  return name.trim();
}

export const label = oldFormat(' Ada ');
