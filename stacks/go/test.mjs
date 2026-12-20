#!/usr/bin/env node
// Proves the go stack. Builds scratch projects the way the installer would
// (stack.json files + the floor in .cook/go/ + fixtures), then checks:
//   1. every stack command passes on fixtures/good, plus lintFile on one file;
//   2. every fixtures/bad/<name>/<name>.go fails exactly the diagnostics on its first line
//      ("// expect: <step> <id>", joined by " + " when one defect trips two tools).
//      Steps: typecheck (go vet; id "vet"), lint (golangci-lint linter name, "gosec:G123"
//      for gosec), floor (ast-grep rule id);
//   3. the floor rules pass their own rule tests (floor/rule-tests);
//   4. lintFile fails on a bad file, and the floor runs on one file;
//   5. rules built from the code (floor/candidates): none on the good project, and each
//      fixtures/candidates/<stem>/ triggers its own candidate only, with a match.
// A fixture with a compile error is checked in a project of its own: golangci-lint
// reports only the compile error when a package does not build.
// Plain Node, no dependencies. Needs go, golangci-lint and ast-grep on PATH.
// `audit` (govulncheck) needs the network; pass --offline to skip it.
// Usage: node stacks/go/test.mjs [--keep] [--offline]
// Work folder: $COOK_STACK_WORK if set, else a new <tmp>/cook-stack-go-XXXXXX per run.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const here = import.meta.dirname;
const keep = process.argv.includes('--keep');
const offline = process.argv.includes('--offline');
const work = fs.realpathSync(process.env.COOK_STACK_WORK
  ? (fs.mkdirSync(process.env.COOK_STACK_WORK, { recursive: true }), process.env.COOK_STACK_WORK)
  : fs.mkdtempSync(path.join(os.tmpdir(), 'cook-stack-go-')));
process.on('exit', () => {
  if (keep) console.log(`work folder kept: ${work}`);
  else fs.rmSync(work, { recursive: true, force: true });
});
const stack = JSON.parse(fs.readFileSync(path.join(here, 'stack.json'), 'utf8'));
const failures = [];
const fail = (msg) => failures.push(msg);
const ok = (msg) => console.log(`ok ${msg}`);
// GOTOOLCHAIN=local: never download a Go toolchain. NO_COLOR keeps output parseable.
const env = { ...process.env, NO_COLOR: '1', GOTOOLCHAIN: 'local', GOFLAGS: '-mod=mod' };

function run(cmd, cwd) {
  const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout, stderr: r.stderr };
}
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

// 0. Tools.
for (const [tool, args] of [['go', 'version'], ['golangci-lint', 'version'], ['ast-grep', '--version']]) {
  const r = run(`${tool} ${args}`, here);
  if (r.code !== 0) { console.error(`${tool} is not on PATH; install it first (brew install ${tool === 'go' ? 'go' : tool}).`); process.exit(2); }
  console.log(`using ${r.out.trim().split('\n')[0]}`);
}

// 1. Config files carry the stack header.
for (const { from } of stack.files) {
  const src = path.join(here, from);
  if (!fs.existsSync(src)) { fail(`missing stack file: ${from}`); continue; }
  if (from.endsWith('.md')) continue;
  const head = fs.readFileSync(src, 'utf8').split('\n')[0];
  if (!head.includes(`cook ${stack.name} stack ${stack.version}`)) fail(`${from}: first line must name "cook ${stack.name} stack ${stack.version}"`);
}

// 2. Scratch projects: stack files, the floor under .cook/go/, then fixtures.
function project(name, fill) {
  const dir = path.join(work, name);
  fs.rmSync(dir, { recursive: true, force: true });
  for (const { from, to } of stack.files) {
    const dest = path.join(dir, to);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(path.join(here, from), dest);
  }
  const floorDest = path.join(dir, '.cook', stack.name, 'floor');
  fs.mkdirSync(path.join(floorDest, 'rules'), { recursive: true });
  fs.copyFileSync(path.join(here, stack.floor.config), path.join(floorDest, 'sgconfig.yml'));
  copyTree(path.join(here, stack.floor.rules), path.join(floorDest, 'rules'));
  copyTree(path.join(here, 'fixtures', 'good'), dir);
  fill?.(dir);
  return dir;
}
fs.mkdirSync(work, { recursive: true });

// 3. Good fixtures pass every command.
const good = project('good');
const steps = ['typecheck', 'lint', 'floor', 'test', ...(offline ? [] : ['audit'])];
const results = await Promise.all(steps.map((step) => new Promise((resolve) => {
  setImmediate(() => resolve([step, run(stack.commands[step], good)]));
})));
for (const [step, r] of results) {
  if (r.code !== 0) fail(`good: "${stack.commands[step]}" exited ${r.code}\n${tail(r.out)}`);
  else ok(`good: ${step}`);
}
if (offline) console.log('skip good: audit (--offline)');
const tests = walk(path.join(here, 'fixtures', 'good')).filter((f) => f.endsWith('_test.go'));
const globbed = new Set(stack.testFiles.flatMap((g) => fs.globSync(g, { cwd: good })));
for (const f of tests) if (!globbed.has(f)) fail(`testFiles does not match ${f}`);
const fileCmd = (key, file) => stack.commands[key].replaceAll('{file}', `'${file}'`);
{
  const t0 = Date.now();
  const r = run(fileCmd('lintFile', 'internal/api/api.go'), good);
  if (r.code !== 0) fail(`lintFile failed on good internal/api/api.go\n${tail(r.out)}`);
  else ok(`lintFile: good file passes (${Date.now() - t0} ms)`);
  const root = run(fileCmd('lintFile', 'cmd/app/main.go'), good);
  if (root.code !== 0) fail(`lintFile failed on good cmd/app/main.go\n${tail(root.out)}`);
  else ok('lintFile: a file in another package passes');
}

// 4. Floor rule tests.
{
  const cfg = path.join(work, 'sgtest.yml');
  const cand = path.join(here, stack.floor.candidates ?? 'floor/candidates/', 'rules');
  fs.writeFileSync(cfg, `ruleDirs:\n  - ${path.join(here, 'floor', 'rules')}\n  - ${cand}\ntestConfigs:\n  - testDir: ${path.join(here, 'floor', 'rule-tests')}\n`);
  const r = run(`ast-grep test -c '${cfg}' --skip-snapshot-tests`, work);
  const rules = walk(path.join(here, stack.floor.rules)).length + walk(cand).length;
  const testsN = walk(path.join(here, 'floor', 'rule-tests')).length;
  if (testsN !== rules) fail(`floor: ${rules} rules but ${testsN} rule tests`);
  if (r.code !== 0) fail(`floor rule tests failed\n${tail(r.out)}`);
  else ok(`floor: ${testsN}/${rules} rules pass their rule tests`);
}

// 5. Bad fixtures: read expectations.
const badRoot = path.join(here, 'fixtures', 'bad');
const expect = new Map();
for (const f of walk(badRoot)) {
  const first = fs.readFileSync(path.join(badRoot, f), 'utf8').split('\n')[0];
  const m = first.match(/^\/\/ expect: (.+)$/);
  const want = m ? m[1].split(' + ').map((x) => x.trim()) : [];
  if (!want.length || want.some((w) => !/^(typecheck|lint|floor) \S+$/.test(w))) {
    fail(`bad/${f}: first line must be "// expect: <step> <id>"`);
    continue;
  }
  expect.set(`internal/bad/${f}`, want);
}

// 6. Each project reports per file; good files must report nothing.
function findings(dir) {
  const found = new Map();
  const add = (file, id) => {
    const k = path.relative(dir, path.resolve(dir, file)).split(path.sep).join('/');
    if (!found.has(k)) found.set(k, new Set());
    found.get(k).add(id);
  };
  const vet = run('go vet ./...', dir);
  for (const line of vet.out.split('\n')) {
    const m = line.match(/^(?:vet: )?(?:\.\/)?(\S+?\.go):\d+:\d+: /);
    if (m) add(m[1], 'typecheck vet');
  }
  const gl = run('golangci-lint run --output.json.path stdout --output.text.path stderr ./...', dir);
  try {
    const issues = JSON.parse(gl.stdout.trim().split('\n')[0]).Issues ?? [];
    for (const i of issues) {
      const rule = i.FromLinter === 'gosec' ? `gosec:${(i.Text.match(/^(G\d+)/) ?? [])[1] ?? '?'}` : i.FromLinter;
      add(i.Pos.Filename, `lint ${rule}`);
    }
  } catch { fail(`golangci-lint did not return JSON in ${path.basename(dir)}:\n${tail(gl.out)}`); }
  const sg = run(`ast-grep scan -c .cook/${stack.name}/floor/sgconfig.yml --json=stream`, dir);
  for (const line of sg.stdout.split('\n').filter(Boolean)) {
    try { const d = JSON.parse(line); add(d.file, `floor ${d.ruleId}`); } catch { /* summary line */ }
  }
  return found;
}
const compiles = (want) => !want.includes('lint typecheck');
const groups = [
  ['bad', [...expect].filter(([, w]) => compiles(w))],
  ...[...expect].filter(([, w]) => !compiles(w)).map(([f, w]) => [`bad-${path.basename(f, '.go')}`, [[f, w]]]),
];
let passed = 0;
for (const [name, files] of groups) {
  const dir = project(name, (d) => {
    for (const [f] of files) {
      const rel = f.slice('internal/bad/'.length);
      fs.mkdirSync(path.dirname(path.join(d, f)), { recursive: true });
      fs.copyFileSync(path.join(badRoot, rel), path.join(d, f));
    }
  });
  const found = findings(dir);
  if (name === 'bad') {
    for (const f of walk(path.join(here, 'fixtures', 'good'))) {
      if (found.has(f)) fail(`good/${f} reported ${[...found.get(f)].join(', ')} in the bad run`);
    }
  }
  for (const [f, want] of files) {
    const w = [...want].sort();
    const got = [...(found.get(f) ?? [])].sort();
    if (got.join('|') === w.join('|')) { passed++; continue; }
    fail(`bad/${f.slice('internal/bad/'.length)}: want [${w.join(', ')}] got [${got.join(', ') || 'nothing'}]`);
  }
  if (name === 'bad') {
    const lf = run(fileCmd('lintFile', 'internal/bad/noctx/noctx.go'), dir);
    if (lf.code === 0 || !lf.out.includes('noctx')) fail(`lintFile did not fail on bad noctx.go\n${tail(lf.out, 8)}`);
    else ok('lintFile: bad file fails');
    const ff = run(fileCmd('floorFile', 'internal/bad/tlsskip/tlsskip.go'), dir);
    if (ff.code === 0 || !ff.out.includes('tls-insecure-skip-verify')) fail(`floorFile did not fail on bad tlsskip.go\n${tail(ff.out, 8)}`);
    else ok('floorFile: bad file fails');
    const fg = run(fileCmd('floorFile', 'internal/api/api.go'), dir);
    if (fg.code !== 0) fail(`floorFile failed on good internal/api/api.go\n${tail(fg.out, 8)}`);
    else ok('floorFile: good file passes');
  }
}
ok(`bad: ${passed}/${expect.size} fixtures fail with exactly the expected diagnostics`);

// 7. Rules built from the code: one scan of the candidate rules and their triggers.
{
  const cdir = path.join(here, stack.floor.candidates);
  const stems = walk(path.join(cdir, 'rules')).map((f) => path.basename(f, '.yml')).sort();
  for (const s of stems) if (!fs.existsSync(path.join(cdir, 'when', `${s}.yml`))) fail(`floor candidate ${s} has no when/${s}.yml`);
  const cfg = path.join(work, 'sgcand.yml');
  fs.writeFileSync(cfg, `ruleDirs:\n  - ${path.join(cdir, 'rules')}\n  - ${path.join(cdir, 'when')}\n`);
  const scan = (dir) => {
    const got = new Map();
    const r = run(`ast-grep scan -c '${cfg}' --json=stream`, dir);
    for (const line of r.stdout.split('\n').filter(Boolean)) {
      try {
        const d = JSON.parse(line);
        const stem = d.ruleId.replace(/-when$/, '');
        if (!got.has(stem)) got.set(stem, new Set());
        got.get(stem).add(d.ruleId.endsWith('-when') ? 'uses' : 'hits');
      } catch { /* summary line */ }
    }
    return got;
  };
  const onGood = scan(good);
  if (onGood.size) fail(`floor candidates fired on the good project: ${[...onGood.keys()].join(', ')}`);
  let cpassed = 0;
  for (const s of stems) {
    const src = path.join(here, 'fixtures', 'candidates', s);
    if (!fs.existsSync(src)) { fail(`floor candidate ${s} has no fixtures/candidates/${s}/`); continue; }
    const dir = path.join(work, `cand-${s}`);
    copyTree(src, dir);
    const got = scan(dir);
    const mine = [...(got.get(s) ?? [])].sort().join('+');
    const others = [...got.keys()].filter((k) => k !== s);
    if (mine === 'hits+uses' && !others.length) cpassed++;
    else fail(`floor candidate ${s}: want uses+hits for itself only, got ${mine || 'nothing'}${others.length ? `; also ${others.join(', ')}` : ''}`);
  }
  ok(`floor candidates: none on the good project; ${cpassed}/${stems.length} found from their own code`);
}

if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
console.log('\nPASS');
