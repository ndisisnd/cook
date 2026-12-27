import fs from 'node:fs/promises';
import path from 'node:path';

// Small JSON documents, one file each.

const last = new Map();   // file -> the last update that was asked for; settles without an error

const fileOf = (dir, name) => path.join(dir, `${name}.json`);

/** The document, or null when there is none. */
export async function readDoc(dir, name) {
  let text;
  try {
    text = await fs.readFile(fileOf(dir, name), 'utf8');
  } catch (err) {
    if (err.code === 'ENOENT') return null;
    throw err;
  }
  return JSON.parse(text);
}

/** Gives back the data. */
export async function writeDoc(dir, name, data) {
  const file = fileOf(dir, name);
  await fs.mkdir(dir, { recursive: true });
  await fs.writeFile(`${file}.tmp`, JSON.stringify(data));
  await fs.rename(`${file}.tmp`, file);
  return data;
}

/** Replaces a document by change(data) and gives back the result. Updates of the same document run one after another. */
export async function updateDoc(dir, name, change) {
  const file = fileOf(dir, name);
  const before = last.get(file);
  const { promise: done, resolve } = Promise.withResolvers();
  last.set(file, done);
  await before;
  try {
    return await writeDoc(dir, name, change(await readDoc(dir, name)));
  } finally {
    if (last.get(file) === done) last.delete(file);
    resolve();
  }
}
