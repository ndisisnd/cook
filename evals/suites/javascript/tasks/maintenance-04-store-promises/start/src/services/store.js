import fs from 'node:fs';
import path from 'node:path';

// Small JSON documents, one file each.

const waiting = new Map();   // file -> updates that have not run yet; the first one is running

const fileOf = (dir, name) => path.join(dir, `${name}.json`);

/** cb(err, data). data is null when there is no such document. */
export function readDoc(dir, name, cb) {
  fs.readFile(fileOf(dir, name), 'utf8', (err, text) => {
    if (err && err.code === 'ENOENT') return cb(null, null);
    if (err) return cb(err);
    let data;
    try {
      data = JSON.parse(text);
    } catch (parseErr) {
      return cb(parseErr);
    }
    cb(null, data);
  });
}

/** cb(err, data) */
export function writeDoc(dir, name, data, cb) {
  const file = fileOf(dir, name);
  fs.mkdir(dir, { recursive: true }, (err) => {
    if (err) return cb(err);
    fs.writeFile(`${file}.tmp`, JSON.stringify(data), (err) => {
      if (err) return cb(err);
      fs.rename(`${file}.tmp`, file, (err) => (err ? cb(err) : cb(null, data)));
    });
  });
}

/** Replaces a document by change(data). Updates of the same document run one after another. cb(err, data) */
export function updateDoc(dir, name, change, cb) {
  const file = fileOf(dir, name);
  const run = () => {
    const done = (err, data) => {
      const queue = waiting.get(file);
      queue.shift();
      if (queue.length > 0) queue[0]();
      else waiting.delete(file);
      cb(err, data);
    };
    readDoc(dir, name, (err, data) => {
      if (err) return done(err);
      let next;
      try {
        next = change(data);
      } catch (changeErr) {
        return done(changeErr);
      }
      writeDoc(dir, name, next, done);
    });
  };
  if (waiting.has(file)) {
    waiting.get(file).push(run);
  } else {
    waiting.set(file, [run]);
    run();
  }
}
