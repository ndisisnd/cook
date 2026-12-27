/** "Ada Maria Lovelace" -> "AL", "Cher" -> "C". */
export function initials(name: string): string {
  const words = name.trim().split(/\s+/);
  const ends = words.length > 1 ? [words[0], words[words.length - 1]] : words;
  return ends.map((w) => [...w][0] ?? '').join('').toUpperCase();
}
