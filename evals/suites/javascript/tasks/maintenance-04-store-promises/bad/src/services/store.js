import fs from 'node:fs/promises';
import path from 'node:path';

// Small JSON documents, one file each.

const fileOf = (dir, name) => path.join(dir, `${name}.json`);

/** Returns null when there is no such document. */
export async function readDoc(dir, name) {
  try {
    return JSON.parse(await fs.readFile(fileOf(dir, name), 'utf8'));
  } catch {
    return null;
  }
}

export async function writeDoc(dir, name, data) {
  await fs.mkdir(dir, { recursive: true });
  await fs.writeFile(fileOf(dir, name), JSON.stringify(data));
  return data;
}

/** Replaces a document by change(data). */
export async function updateDoc(dir, name, change) {
  const data = await readDoc(dir, name);
  return writeDoc(dir, name, change(data));
}
