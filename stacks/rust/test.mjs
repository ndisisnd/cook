#!/usr/bin/env node
// Proves the rust stack. Builds scratch projects the way the installer would (stack.json
// files, layer/lints.toml added to Cargo.toml, the floor in .cook/rust/), then checks:
//   1. every stack command passes on fixtures/good, whose crates write their own #[allow];
//   2. every fixtures/bad/lint/<name>.rs fails exactly the lint on its first line
//      ("// expect: lint <code>", or "lintFile rustfmt"), as one example target each;
//   3. every fixtures/bad/floor/<name>.rs fails exactly its floor rule. These are only
//      scanned, never compiled, so they need no crates;
//   4. the floor rules pass their own rule tests;
//   5. lintFile and floorFile fail on a bad file and pass on a good one, and lintFile
//      reports only that file, not its child modules;
//   6. rules built from the code (floor/candidates): none on the good project, and each
//      fixtures/candidates/<stem>/ triggers its own candidate only, with a match.
// Plain Node, no dependencies. Needs cargo with clippy and rustfmt, and ast-grep, on PATH.
// The crates come from crates.io the first time. `audit` needs cargo-deny and the network;
// pass --offline to skip it.
// Usage: node stacks/rust/test.mjs [--keep] [--offline]
// Work folder: $COOK_STACK_WORK if set, else a new <tmp>/cook-stack-rust-XXXXXX per run.
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const here = import.meta.dirname;
const keep = process.argv.includes('--keep');
const offline = process.argv.includes('--offline');
const work = fs.realpathSync(process.env.COOK_STACK_WORK
  ? (fs.mkdirSync(process.env.COOK_STACK_WORK, { recursive: true }), process.env.COOK_STACK_WORK)
  : fs.mkdtempSync(path.join(os.tmpdir(), 'cook-stack-rust-')));
process.on('exit', () => {
  if (keep) console.log(`work folder kept: ${work}`);
  else fs.rmSync(work, { recursive: true, force: true });
});
const stack = JSON.parse(fs.readFileSync(path.join(here, 'stack.json'), 'utf8'));
const EDITION = '2024';
const failures = [];
const fail = (msg) => failures.push(msg);
const ok = (msg) => console.log(`ok ${msg}`);
const env = { ...process.env, NO_COLOR: '1', CARGO_TERM_COLOR: 'never' };
delete env.CARGO_TARGET_DIR;

function run(cmd, cwd) {
  const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout, stderr: r.stderr };
}
const runAsync = (cmd, cwd) => new Promise((resolve) => {
  const p = spawn(cmd, { cwd, env, shell: true });
  let out = ''; let stdout = '';
  p.stdout.on('data', (d) => { out += d; stdout += d; });
  p.stderr.on('data', (d) => { out += d; });
  p.on('close', (code) => resolve({ code, out, stdout }));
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
const cmdOf = (key, file) => stack.commands[key].replaceAll('{edition}', EDITION).replaceAll('{file}', `'${file}'`);

// 0. Tools.
for (const cmd of ['cargo --version', 'cargo clippy --version', 'rustfmt --version', 'ast-grep --version',
  ...(offline ? [] : ['cargo deny --version'])]) {
  const r = run(cmd, here);
  if (r.code !== 0) { console.error(`\`${cmd}\` failed; install it first (see stacks/SPEC.md, "Rust stacks").`); process.exit(2); }
  console.log(`using ${r.out.trim().split('\n')[0]}`);
}

// 1. Config files carry the stack header.
const lints = fs.readFileSync(path.join(here, 'layer', 'lints.toml'), 'utf8');
for (const from of [...stack.files.map((f) => f.from), 'layer/lints.toml']) {
  const src = path.join(here, from);
  if (!fs.existsSync(src)) { fail(`missing stack file: ${from}`); continue; }
  if (from.endsWith('.md')) continue;
  const head = fs.readFileSync(src, 'utf8').split('\n')[0];
  if (!head.includes(`cook ${stack.name} stack ${stack.version}`)) fail(`${from}: first line must name "cook ${stack.name} stack ${stack.version}"`);
}

// 2. Scratch projects.
function project(name, fill) {
  const dir = path.join(work, name);
  fs.rmSync(dir, { recursive: true, force: true });
  copyTree(path.join(here, 'fixtures', 'good'), dir);
  fs.appendFileSync(path.join(dir, 'Cargo.toml'), `\n${lints}`);
  for (const { from, to } of stack.files) {
    fs.mkdirSync(path.dirname(path.join(dir, to)), { recursive: true });
    fs.copyFileSync(path.join(here, from), path.join(dir, to));
  }
  const floorDest = path.join(dir, '.cook', stack.name, 'floor');
  fs.mkdirSync(path.join(floorDest, 'rules'), { recursive: true });
  fs.copyFileSync(path.join(here, stack.floor.config), path.join(floorDest, 'sgconfig.yml'));
  copyTree(path.join(here, stack.floor.rules), path.join(floorDest, 'rules'));
  fill?.(dir);
  return dir;
}
const good = project('good');
const lintBad = path.join(here, 'fixtures', 'bad', 'lint');
const floorBad = path.join(here, 'fixtures', 'bad', 'floor');
const bad = project('bad', (d) => { copyTree(lintBad, path.join(d, 'examples')); copyTree(floorBad, path.join(d, 'scan')); });

// 3. The good project passes every command, while the bad one is checked beside it.
const steps = ['typecheck', 'lint', 'floor', 'test', ...(offline ? [] : ['audit'])];
const fetched = run('cargo fetch --locked', good);
if (fetched.code !== 0) { console.error(`cargo fetch failed\n${tail(fetched.out)}`); process.exit(1); }
const badLint = runAsync('cargo clippy --workspace --all-targets --keep-going --message-format=json', bad);
for (const step of steps) {
  const r = await runAsync(cmdOf(step), good);
  if (r.code !== 0) fail(`good: "${cmdOf(step)}" exited ${r.code}\n${tail(r.out)}`);
  else ok(`good: ${step}`);
}
if (offline) console.log('skip good: audit (--offline)');
for (const f of walk(good).filter((x) => x.endsWith('.rs') && !x.startsWith('target/'))) {
  const r = run(cmdOf('lintFile', f), good);
  if (r.code !== 0) fail(`lintFile failed on good ${f}\n${tail(r.out)}`);
}
for (const f of walk(path.join(good, 'tests'))) {
  if (!stack.testFiles.some((g) => fs.globSync(g, { cwd: good }).includes(`tests/${f}`))) fail(`testFiles does not match tests/${f}`);
}

// 4. Bad fixtures fail with exactly their expected diagnostic.
const expectOf = (file) => (fs.readFileSync(file, 'utf8').split('\n')[0].match(/^\/\/ expect: (\S+) (\S+)$/) ?? []).slice(1);
const found = new Map();
const add = (file, id) => { if (!found.has(file)) found.set(file, new Set()); found.get(file).add(id); };
for (const line of (await badLint).stdout.split('\n').filter((l) => l.startsWith('{'))) {
  const m = JSON.parse(line);
  const code = m.message?.code?.code;
  if (m.reason === 'compiler-message' && code) add(m.message.spans.find((s) => s.is_primary).file_name, `lint ${code}`);
}
const scan = run(`${stack.commands.floor} --json=stream`, bad);
for (const line of scan.stdout.split('\n').filter((l) => l.startsWith('{'))) {
  const d = JSON.parse(line);
  add(d.file, `floor ${d.ruleId}`);
}
for (const f of walk(lintBad)) if (run(cmdOf('lintFile', `examples/${f}`), bad).code !== 0) add(`examples/${f}`, 'lintFile rustfmt');
let passed = 0; let total = 0;
for (const [dir, src] of [['examples', lintBad], ['scan', floorBad]]) {
  for (const f of walk(src)) {
    total++;
    const want = expectOf(path.join(src, f)).join(' ');
    const got = [...(found.get(`${dir}/${f}`) ?? [])].sort().join(', ');
    if (want && got === want) passed++;
    else fail(`bad ${f}: want [${want || 'an "// expect:" line'}] got [${got || 'nothing'}]`);
  }
}
for (const f of [...found.keys()].filter((k) => !/^(examples|scan)\//.test(k))) fail(`good file ${f} reported ${[...found.get(f)].join(', ')}`);
ok(`bad: ${passed}/${total} fixtures fail with exactly the expected diagnostics`);

// 5. One file at a time.
{
  const lf = run(cmdOf('floorFile', 'scan/shellc.rs'), bad);
  if (lf.code === 0 || !lf.out.includes('command-shell-c')) fail(`floorFile did not fail on shellc.rs\n${tail(lf.out, 8)}`);
  const lg = run(cmdOf('floorFile', 'src/lib.rs'), bad);
  if (lg.code !== 0) fail(`floorFile failed on good src/lib.rs\n${tail(lg.out, 8)}`);
  fs.mkdirSync(path.join(bad, 'src', 'parent'), { recursive: true });
  fs.writeFileSync(path.join(bad, 'src', 'parent.rs'), 'mod child;\n');
  fs.writeFileSync(path.join(bad, 'src', 'parent', 'child.rs'), 'fn  a( ) {}\n');
  const one = run(cmdOf('lintFile', 'src/parent.rs'), bad);
  if (one.code !== 0) fail(`lintFile reported a child module of a clean file\n${tail(one.out, 8)}`);
  else ok('floorFile and lintFile check one file only');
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
  if (r.code !== 0) fail(`floor rule tests failed\n${tail(r.out)}`);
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
  fs.rmSync(path.join(good, 'target'), { recursive: true, force: true });
  const onGood = hits(good);
  if (onGood.size) fail(`floor candidates fired on the good project: ${[...onGood.keys()].join(', ')}`);
  let n = 0;
  for (const s of stems) {
    const got = hits(path.join(here, 'fixtures', 'candidates', s));
    const mine = [...(got.get(s) ?? [])].sort().join('+');
    if (mine === 'hits+uses' && got.size === 1) n++;
    else fail(`floor candidate ${s}: want uses+hits for itself only, got ${mine || 'nothing'} (${[...got.keys()].join(', ')})`);
  }
  ok(`floor candidates: none on the good project; ${n}/${stems.length} found from their own code`);
}

if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
console.log('\nPASS');
