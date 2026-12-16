#!/usr/bin/env node
// Proves the css kit: good/ passes Stylelint and Sass; each bad/*.css fails
// Stylelint with exactly the rules on its first line, and each bad/*.scss fails
// Sass on the named fatal deprecation. Usage: node kits/css/check.mjs
import fs from 'node:fs';
import path from 'node:path';
import { kit } from '../_lib.mjs';

const k = kit(import.meta.dirname);
const { commands } = k.spec;
k.install();
const sass = (file, cwd) => k.run(commands.sass.replace('{file}', file).replace('{out}', path.join(cwd, 'out.css')), cwd);

const good = k.project('good', [['good', 'src']]);
const g = k.run(commands.lint, good);
if (g.code !== 0) k.failures.push(`good: stylelint exited ${g.code}\n${g.out.trim().split('\n').slice(-30).join('\n')}`);
else console.log('ok good: lint');
for (const f of k.list('good').filter((f) => f.endsWith('.scss'))) {
  const r = sass(f, good);
  if (r.code !== 0) k.failures.push(`good/${path.basename(f)}: sass exited ${r.code}\n${r.out}`);
  else console.log(`ok good/${path.basename(f)}: sass`);
}

const bad = k.project('bad', [['good', 'src'], ['bad', 'src']]);
const found = new Map();
const lint = k.run(`${commands.lint} --formatter json`, bad);
k.collectJson(found, 'lint', lint.stdout.trim() || lint.out.slice(lint.out.indexOf('[')), 'rule');
for (const f of k.list('bad').filter((f) => f.endsWith('.scss'))) {
  const r = sass(f, bad);
  if (r.code === 0) continue;
  for (const m of r.out.matchAll(/sass-lang\.com\/d\/([a-z-]+)/g)) k.add(found, f, `sass ${m[1]}`);
}
k.assertBad(found, k.list('bad'), fs.readdirSync(path.join(import.meta.dirname, 'good')));
k.done();
