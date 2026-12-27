/** "Ada Maria Lovelace" -> "AL", "Cher" -> "C". */
export function initials(name: string): string {
  const parts = name.split(' ');
  const first = parts[0][0].toUpperCase();
  if (parts.length === 1) return first;
  return first + parts[parts.length - 1][0].toUpperCase();
}
