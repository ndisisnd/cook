#!/usr/bin/env node
// Proves the kotlin stack. Builds scratch projects the way the installer would (stack.json
// files, the floor in .cook/kotlin/), then checks:
//   1. every stack command passes on fixtures/good, whose code uses the safe forms;
//   2. fixtures/bad: compile/ fails in the compiler, format/ in ktlint and floor/ in the
//      floor, each file with exactly the problem on its first line ("// expect: <tool> <id>");
//   3. Android Lint passes on fixtures/android and reports both problems in fixtures/android-bad;
//   4. the floor rules pass their own rule tests;
//   5. rules built from the code (floor/candidates): none on the good project, and each
//      fixtures/candidates/<stem>/ triggers its own candidate only, with a match.
// Plain Node, no dependencies. Needs Java 17+, gradle, ktlint and ast-grep on PATH. Libraries
// come from Maven Central and Google the first time. Step 3 needs ANDROID_HOME, and is skipped
// with a message without it (set COOK_REQUIRE_ANDROID=1 to fail instead, as GitHub does).
// Usage: node stacks/kotlin/test.mjs [--keep]
// Work folder: $COOK_STACK_WORK if set, else a new <tmp>/cook-stack-kotlin-XXXXXX per run.
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const here = import.meta.dirname;
const keep = process.argv.includes('--keep');
const work = fs.realpathSync(process.env.COOK_STACK_WORK
  ? (fs.mkdirSync(process.env.COOK_STACK_WORK, { recursive: true }), process.env.COOK_STACK_WORK)
  : fs.mkdtempSync(path.join(os.tmpdir(), 'cook-stack-kotlin-')));
process.on('exit', () => {
  if (keep) console.log(`work folder kept: ${work}`);
  else fs.rmSync(work, { recursive: true, force: true });
});
const stack = JSON.parse(fs.readFileSync(path.join(here, 'stack.json'), 'utf8'));
const failures = [];
const fail = (msg) => failures.push(msg);
const ok = (msg) => console.log(`ok ${msg}`);
const env = { ...process.env, NO_COLOR: '1', TERM: 'dumb' };

function run(cmd, cwd) {
  const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout };
}
const runAsync = (cmd, cwd) => new Promise((resolve) => {
  const p = spawn(cmd, { cwd, env, shell: true });
  let out = '';
  p.stdout.on('data', (d) => { out += d; });
  p.stderr.on('data', (d) => { out += d; });
  p.on('close', (code) => resolve({ code, out }));
});
const tail = (s, n = 30) => s.trim().split('\n').slice(-n).join('\n');
const walk = (dir) => fs.existsSync(dir)
  ? fs.readdirSync(dir, { recursive: true }).filter((f) => fs.statSync(path.join(dir, f)).isFile()).map((f) => f.split(path.sep).join('/'))
  : [];
const copyTree = (src, dest) => {
  for (const f of walk(src)) {
    fs.mkdirSync(path.dirname(path.join(dest, f)), { recursive: true });
    fs.copyFileSync(path.join(src, f), path.join(dest, f));
  }
};
const cmdOf = (key, file) => stack.commands[key].replaceAll('{file}', `'${file}'`);
const fixture = (...p) => path.join(here, 'fixtures', ...p);

// 0. Tools.
for (const cmd of ['java -version', 'gradle --version', 'ktlint --version', 'ast-grep --version']) {
  const r = run(cmd, here);
  if (r.code !== 0) { console.error(`\`${cmd}\` failed; install it first (see stacks/SPEC.md, "Kotlin stacks").`); process.exit(2); }
  console.log(`using ${r.out.split('\n').find((l) => /\d+\.\d+/.test(l))?.trim()}`);
}

// 1. The config file carries the stack header.
const head = fs.readFileSync(path.join(here, '.editorconfig'), 'utf8').split('\n')[0];
if (!head.includes(`cook ${stack.name} stack ${stack.version}`)) fail(`.editorconfig: first line must name "cook ${stack.name} stack ${stack.version}"`);

// 2. Scratch projects. ./gradlew stands in for the wrapper, which is a binary file.
function project(name, from, fill) {
  const dir = path.join(work, name);
  fs.rmSync(dir, { recursive: true, force: true });
  copyTree(fixture(from), dir);
  fs.writeFileSync(path.join(dir, 'gradlew'), '#!/bin/sh\nexec gradle --console=plain "$@"\n', { mode: 0o755 });
  for (const f of stack.files) {
    fs.mkdirSync(path.dirname(path.join(dir, f.to)), { recursive: true });
    fs.copyFileSync(path.join(here, f.from), path.join(dir, f.to));
  }
  const floorDest = path.join(dir, '.cook', stack.name, 'floor');
  fs.mkdirSync(path.join(floorDest, 'rules'), { recursive: true });
  fs.copyFileSync(path.join(here, stack.floor.config), path.join(floorDest, 'sgconfig.yml'));
  copyTree(path.join(here, stack.floor.rules), path.join(floorDest, 'rules'));
  fill?.(dir);
  return dir;
}
const good = project('good', 'good');
const SRC = 'src/main/kotlin/app';
const bad = project('bad', 'good', (d) => copyTree(fixture('bad', 'compile'), path.join(d, SRC)));
const scan = project('scan', 'good', (d) => {
  for (const k of ['format', 'floor']) copyTree(fixture('bad', k), path.join(d, SRC));
});
const expectOf = (file) => (fs.readFileSync(file, 'utf8').split('\n')[0].match(/^\/\/ expect: (\S+) (.+)$/) ?? []).slice(1);

// 3. The good project passes every command, while the bad one compiles beside it.
const badCompile = runAsync(cmdOf('typecheck'), bad);
for (const step of ['typecheck', 'test', 'floor']) {
  const r = await runAsync(cmdOf(step), good);
  if (r.code !== 0) fail(`good: "${cmdOf(step)}" exited ${r.code}\n${tail(r.out)}`);
  else ok(`good: ${step}`);
}
for (const f of walk(path.join(good, 'src'))) {
  const r = run(cmdOf('lintFile', `src/${f}`), good);
  if (r.code !== 0) fail(`lintFile failed on good src/${f}\n${tail(r.out)}`);
}
const tests = walk(good).filter((f) => f.endsWith('Test.kt') && !f.startsWith('build/'));
for (const f of tests) if (!stack.testFiles.some((g) => path.matchesGlob(f, g))) fail(`testFiles does not match ${f}`);

// 4. Bad fixtures fail with exactly their expected problem.
const found = new Map();
const add = (name, id) => { if (!found.has(name)) found.set(name, new Set()); found.get(name).add(id); };
const compiled = await badCompile;
for (const m of compiled.out.matchAll(/^e: (?:file:\/\/)?(\S+\.kt):\d+:\d+:? (.+)$/gm)) add(path.basename(m[1]), `compiler ${m[2]}`);
if (compiled.code === 0) fail('bad: the compiler exited 0');
for (const line of run(`${stack.commands.floor} --json=stream`, scan).stdout.split('\n').filter((l) => l.startsWith('{'))) {
  const d = JSON.parse(line);
  add(path.basename(d.file), `floor ${d.ruleId}`);
}
for (const f of walk(fixture('bad', 'format'))) {
  const r = run(cmdOf('lintFile', `${SRC}/${f}`), scan);
  if (r.code !== 1) fail(`lintFile exited ${r.code} on ${f}, not 1`);
  for (const m of r.out.matchAll(/\((standard:[\w-]+)\)/g)) add(f, `ktlint ${m[1]}`);
}
let passed = 0; let total = 0;
for (const f of walk(fixture('bad'))) {
  total++;
  const name = path.basename(f);
  const want = expectOf(fixture('bad', f)).join(' ');
  const got = [...(found.get(name) ?? [])];
  // Compiler messages go on after the expected words, and ktlint can name a second rule for one slip.
  const hit = got.filter((g) => g.startsWith(want));
  const others = got.filter((g) => !g.startsWith(want) && !(want.startsWith('ktlint') && g.startsWith('ktlint')));
  if (want && hit.length && !others.length) passed++;
  else fail(`bad ${f}: want [${want || 'an "// expect:" line'}] got [${got.join(', ') || 'nothing'}]`);
  found.delete(name);
}
for (const [f, ids] of found) fail(`good file ${f} reported ${[...ids].join(', ')}`);
ok(`bad: ${passed}/${total} fixtures fail with exactly the expected problem`);
{
  const lf = run(cmdOf('floorFile', `${SRC}/Shell.kt`), scan);
  if (lf.code === 0 || !lf.out.includes('command-shell-c')) fail(`floorFile did not fail on Shell.kt\n${tail(lf.out, 8)}`);
  const lg = run(cmdOf('floorFile', `${SRC}/Orders.kt`), scan);
  if (lg.code !== 0) fail(`floorFile failed on good Orders.kt\n${tail(lg.out, 8)}`);
}

// 5. Android Lint.
if (!process.env.ANDROID_HOME) {
  if (process.env.COOK_REQUIRE_ANDROID) fail('ANDROID_HOME is not set');
  else console.log('skip android: ANDROID_HOME is not set');
} else {
  const app = project('android', 'android');
  const clean = run(cmdOf('lint'), app);
  if (clean.code !== 0) fail(`android: lint failed on the good app\n${tail(clean.out)}`);
  else ok('android: lint');
  copyTree(fixture('android-bad'), path.join(app, 'app/src/main/kotlin/app/sample'));
  const dirty = run(cmdOf('lint'), app);
  const report = dirty.out.match(/full lint text report is located at:\s*\n\s*(\S.*\.txt)/)?.[1];
  const text = report && fs.existsSync(report) ? fs.readFileSync(report, 'utf8') : '';
  const got = [...new Set([...text.matchAll(/: Error: .*\[(\w+)\]/g)].map((m) => m[1]))].sort().join(', ');
  const want = expectOf(fixture('android-bad', 'TwoProblems.kt'))[1];
  if (dirty.code === 0 || got !== want) fail(`android: want [${want}] got [${got}] (exit ${dirty.code})\n${tail(dirty.out)}`);
  else ok(`android: lint reports ${got}`);
}

// 6. Floor rule tests.
const cdir = path.join(here, stack.floor.candidates);
{
  const cfg = path.join(work, 'sgtest.yml');
  fs.writeFileSync(cfg, `ruleDirs:\n  - ${path.join(here, 'floor', 'rules')}\n  - ${path.join(cdir, 'rules')}\ntestConfigs:\n  - testDir: ${path.join(here, 'floor', 'rule-tests')}\n`);
  const r = run(`ast-grep test -c '${cfg}' --skip-snapshot-tests`, work);
  const rules = walk(path.join(here, stack.floor.rules)).length + walk(path.join(cdir, 'rules')).length;
  const n = walk(path.join(here, 'floor', 'rule-tests')).length;
  if (n !== rules) fail(`floor: ${rules} rules but ${n} rule tests`);
  if (r.code !== 0 || !r.out.includes(`${n} passed`)) fail(`floor rule tests failed\n${tail(r.out)}`);
  else ok(`floor: ${n}/${rules} rules pass their rule tests`);
}

// 7. Rules built from the code.
{
  const stems = walk(path.join(cdir, 'rules')).map((f) => path.basename(f, '.yml')).sort();
  const cfg = path.join(work, 'sgcand.yml');
  fs.writeFileSync(cfg, `ruleDirs:\n  - ${path.join(cdir, 'rules')}\n  - ${path.join(cdir, 'when')}\n`);
  const hits = (dir) => {
    const got = new Map();
    for (const line of run(`ast-grep scan -c '${cfg}' --json=stream`, dir).stdout.split('\n').filter((l) => l.startsWith('{'))) {
      const id = JSON.parse(line).ruleId;
      const stem = id.replace(/-when$/, '');
      if (!got.has(stem)) got.set(stem, new Set());
      got.get(stem).add(id.endsWith('-when') ? 'uses' : 'hits');
    }
    return got;
  };
  const onGood = hits(path.join(good, 'src'));
  if (onGood.size) fail(`floor candidates fired on the good project: ${[...onGood.keys()].join(', ')}`);
  let n = 0;
  for (const s of stems) {
    const got = hits(fixture('candidates', s));
    const mine = [...(got.get(s) ?? [])].sort().join('+');
    if (mine === 'hits+uses' && got.size === 1) n++;
    else fail(`floor candidate ${s}: want uses+hits for itself only, got ${mine || 'nothing'} (${[...got.keys()].join(', ')})`);
  }
  ok(`floor candidates: none on the good project; ${n}/${stems.length} found from their own code`);
}

if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
console.log('\nPASS');
