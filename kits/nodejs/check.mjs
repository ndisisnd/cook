#!/usr/bin/env node
// Proves the node kit: good/ passes tsc and ESLint; each bad/ file fails with
// exactly the diagnostics on its first line. Usage: node kits/nodejs/check.mjs
import path from 'node:path';
import { kit } from '../_lib.mjs';

const k = kit(import.meta.dirname);
const { commands } = k.spec;
k.install();

const good = k.project('good', [['good', 'src']]);
for (const step of ['typecheck', 'lint']) {
  const r = k.run(commands[step], good);
  if (r.code !== 0) k.failures.push(`good: ${commands[step]} exited ${r.code}\n${r.out.trim().split('\n').slice(-30).join('\n')}`);
  else console.log(`ok good: ${step}`);
}

const bad = k.project('bad', [['good', 'src'], ['bad', 'src']]);
const found = new Map();
for (const line of k.run(commands.typecheck, bad).out.split('\n')) {
  const m = line.match(/^(.+?)\(\d+,\d+\): error (TS\d+)/) ?? line.match(/^(.+?):\d+:\d+ - error (TS\d+)/);
  if (m) k.add(found, m[1], `typecheck ${m[2]}`);
}
k.collectJson(found, 'lint', k.run(`${commands.lint} --format json`, bad).stdout, 'ruleId');
k.assertBad(found, k.list('bad'), k.list('good').map((f) => path.basename(f)));
k.done();
