#!/usr/bin/env node
// Proves the next kit: good/ lints clean and builds; each bad/lint file fails
// ESLint with exactly the rules on its first line; each bad/build-* overlay makes
// `next build` fail with the named error. Usage: node kits/nextjs/check.mjs
import fs from 'node:fs';
import path from 'node:path';
import { kit } from '../_lib.mjs';

const k = kit(import.meta.dirname);
const { commands } = k.spec;
const tail = (s) => s.trim().split('\n').slice(-30).join('\n');
// What `next build` prints for each build defect.
const buildErrors = {
  'sync-request-api': /Property '(get|id)' does not exist on type 'Promise</,
  'missing-default': /is missing a matching page or default\.tsx in @/,
};
k.install();
// The check links node_modules from a shared folder; Turbopack only resolves inside its root.
const project = (name, copies) => {
  const dir = k.project(name, copies);
  const root = JSON.stringify(k.work);
  fs.writeFileSync(path.join(dir, 'next.config.mjs'), `const config = { turbopack: { root: ${root} }, outputFileTracingRoot: ${root} };\nexport default config;\n`);
  return dir;
};

const good = project('good', [['good', '.']]);
for (const step of ['lint', 'build']) {
  const r = k.run(commands[step], good);
  if (r.code !== 0) k.failures.push(`good: ${commands[step]} exited ${r.code}\n${tail(r.out)}`);
  else console.log(`ok good: ${step}`);
}

const lint = k.project('bad-lint', [['good', '.'], ['bad/lint', 'components']]);
const found = new Map();
k.collectJson(found, 'lint', k.run(`${commands.lint} --format json`, lint).stdout, 'ruleId');
k.assertBad(found, k.list('bad/lint'), ['layout.tsx', 'page.tsx', 'default.tsx']);

for (const dir of fs.readdirSync(path.join(import.meta.dirname, 'bad')).filter((d) => d.startsWith('build-'))) {
  const files = fs.readdirSync(path.join(import.meta.dirname, 'bad', dir), { recursive: true })
    .map((f) => path.join(import.meta.dirname, 'bad', dir, f)).filter((f) => fs.statSync(f).isFile());
  const id = files.flatMap((f) => k.expected(f)).find((e) => e.startsWith('build '))?.slice(6);
  const proj = project(dir, [['good', '.'], [`bad/${dir}`, '.']]);
  const r = k.run(commands.build, proj);
  if (!id || !buildErrors[id]) k.failures.push(`bad/${dir}: needs an "expect: build <id>" line with a known id`);
  else if (r.code === 0) k.failures.push(`bad/${dir}: next build passed, want ${id}`);
  else if (!buildErrors[id].test(r.out)) k.failures.push(`bad/${dir}: next build failed without ${id}\n${tail(r.out)}`);
  else console.log(`ok bad/${dir}: build ${id}`);
}
k.done();
