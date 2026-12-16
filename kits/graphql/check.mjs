#!/usr/bin/env node
// Proves the graphql kit: good/ lints clean; each bad/ file fails ESLint with
// exactly the rules on its first line; diff/good.graphql is a safe change from
// diff/deployed.graphql, and each diff/bad file makes graphql-inspector exit
// non-zero with exactly the breaking change on its first line.
// Usage: node kits/graphql/check.mjs
import path from 'node:path';
import { kit } from '../_lib.mjs';

const k = kit(import.meta.dirname);
const { commands } = k.spec;
k.install();

const good = k.project('good', [['good', '.']]);
const g = k.run(commands.lint, good);
if (g.code !== 0) k.failures.push(`good: lint exited ${g.code}\n${g.out.trim().split('\n').slice(-30).join('\n')}`);
else console.log('ok good: lint');

const bad = k.project('bad', [['good', '.'], ['bad', '.']]);
const found = new Map();
k.collectJson(found, 'lint', k.run(`${commands.lint} --format json`, bad).stdout, 'ruleId');
k.assertBad(found, [...k.list('bad/schema'), ...k.list('bad/operations')], ['schema.graphql', 'user-profile.graphql']);

const diffDir = path.join(import.meta.dirname, 'diff');
const diff = (file) => k.run(commands.diff.replace('{old}', path.join(diffDir, 'deployed.graphql')).replace('{new}', file), good);
const safe = diff(path.join(diffDir, 'good.graphql'));
if (safe.code !== 0) k.failures.push(`diff/good.graphql: inspector exited ${safe.code}\n${safe.out}`);
else console.log('ok diff/good.graphql: no breaking change');
const breaking = new Map();
for (const f of k.list('diff/bad')) {
  const r = diff(f);
  if (r.code === 0) continue;
  for (const m of r.out.matchAll(/✖\s+(.+)/g)) k.add(breaking, f, `diff ${m[1].trim()}`);
}
k.assertBad(breaking, k.list('diff/bad'));
k.done();
