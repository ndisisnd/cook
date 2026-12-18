#!/usr/bin/env node
// Proves the python stack. Builds scratch projects the way the installer would
// (stack.json files + fixtures), then checks:
//   1. every stack command passes on fixtures/good, plus lintFile, testByTag and the scripts;
//   2. every fixtures/bad file fails exactly the diagnostics on its first line
//      ("# expect: <step> <id>", joined by " + " when one defect trips two tools).
//      Static steps: typecheck (ty rule), lint (Ruff code, or "format"), pattern (ast-grep rule).
//      Run-time steps: test / coverage, where <id> is text the failing run must print;
//   3. fixtures/install.json: dependency changes the install guard must refuse.
// Plain Node, no dependencies. Needs uv on PATH (uses uv 0.13 through uvx when the local uv is older).
// Usage: node stacks/python/test.mjs [--keep]
// Work folder: $COOK_STACK_WORK if set, else a new <tmp>/cook-stack-python-XXXXXX per run,
// so concurrent runs never share files. It is removed when the run ends (pass or fail)
// unless --keep is given.
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const here = import.meta.dirname;
const keep = process.argv.includes('--keep');
// Real path: tools report resolved paths (macOS /var -> /private/var), which must match.
const work = fs.realpathSync(process.env.COOK_STACK_WORK
  ? (fs.mkdirSync(process.env.COOK_STACK_WORK, { recursive: true }), process.env.COOK_STACK_WORK)
  : fs.mkdtempSync(path.join(os.tmpdir(), 'cook-stack-python-')));
process.on('exit', () => {
  if (keep) console.log(`work folder kept: ${work}`);
  else fs.rmSync(work, { recursive: true, force: true });
});
const stack = JSON.parse(fs.readFileSync(path.join(here, 'stack.json'), 'utf8'));
const UV_FALLBACK = '0.13.16';
const failures = [];
const fail = (msg) => failures.push(msg);
const ok = (msg) => console.log(`ok ${msg}`);

// 0. A uv new enough for `required-version = ">=0.13"`.
const env = { ...process.env, NO_COLOR: '1', FORCE_COLOR: '0', UV_NO_PROGRESS: '1' };
{
  const v = spawnSync('uv', ['--version'], { encoding: 'utf8' }).stdout ?? '';
  const [maj, min] = (v.match(/uv (\d+)\.(\d+)/) ?? []).slice(1).map(Number);
  if (!(maj > 0 || min >= 13)) {
    const bin = execFileSync('uvx', ['--from', `uv==${UV_FALLBACK}`, 'python', '-c', 'import uv; print(uv.find_uv_bin())'], { encoding: 'utf8' }).trim();
    env.PATH = `${path.dirname(bin)}${path.delimiter}${env.PATH}`;
    console.log(`local ${v.trim() || 'uv missing'}; using uv ${UV_FALLBACK} from uvx`);
  }
}

function run(cmd, cwd) {
  const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout };
}
const tail = (s, n = 30) => s.trim().split('\n').slice(-n).join('\n');
const walk = (dir) => fs.existsSync(dir)
  ? fs.readdirSync(dir, { recursive: true }).filter((f) => fs.statSync(path.join(dir, f)).isFile()).map((f) => f.split(path.sep).join('/'))
  : [];

// 1. Config files carry the stack header (R8).
for (const { from } of stack.files) {
  const src = path.join(here, from);
  if (!fs.existsSync(src)) { fail(`missing stack file: ${from}`); continue; }
  if (from.endsWith('.md')) continue;
  const head = fs.readFileSync(src, 'utf8').split('\n')[0];
  if (!head.includes(`cook ${stack.name} stack ${stack.version}`)) fail(`${from}: first line must name "cook ${stack.name} stack ${stack.version}"`);
}

// 2. Scratch projects. The good one is locked once; the others reuse its lockfile.
const deps = fs.readFileSync(path.join(here, 'fixtures', 'dependencies.txt'), 'utf8').split('\n').filter(Boolean);
const depsLine = `dependencies = [${deps.map((d) => JSON.stringify(d)).join(', ')}]`;
function project(name, fixtureDirs) {
  const dir = path.join(work, name);
  fs.rmSync(dir, { recursive: true, force: true });
  for (const { from, to } of stack.files) {
    const dest = path.join(dir, to);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(path.join(here, from), dest);
  }
  const pp = path.join(dir, 'pyproject.toml');
  fs.writeFileSync(pp, fs.readFileSync(pp, 'utf8').replace(/^dependencies = \[\]$/m, depsLine));
  for (const fd of fixtureDirs) {
    const root = path.join(here, 'fixtures', fd);
    for (const f of walk(root)) {
      fs.mkdirSync(path.dirname(path.join(dir, f)), { recursive: true });
      fs.copyFileSync(path.join(root, f), path.join(dir, f));
    }
  }
  const lock = path.join(work, 'good', 'uv.lock');
  if (name === 'good') {
    const r = run('uv lock', dir);
    if (r.code !== 0) { console.error(tail(r.out)); throw new Error('uv lock failed on the good project'); }
  } else fs.copyFileSync(lock, path.join(dir, 'uv.lock'));
  const s = run(stack.commands.install, dir);
  if (s.code !== 0) { console.error(tail(s.out)); throw new Error(`${stack.commands.install} failed in ${name}`); }
  return dir;
}
fs.mkdirSync(work, { recursive: true });

// 3. Good fixtures pass every command.
const good = project('good', ['good']);
ok('good: install');
for (const step of ['typecheck', 'lint', 'test', 'coverage', 'audit']) {
  const r = run(stack.commands[step], good);
  if (r.code !== 0) fail(`good: "${stack.commands[step]}" exited ${r.code}\n${tail(r.out)}`);
  else ok(`good: ${step}`);
}
const tests = walk(path.join(here, 'fixtures', 'good')).filter((f) => /^tests\/(.+\/)?test_[^/]+\.py$/.test(f));
const globbed = new Set(stack.testFiles.flatMap((g) => fs.globSync(g, { cwd: good })));
for (const f of tests) if (!globbed.has(f)) fail(`testFiles does not match ${f}`);
const lintOne = (file, cwd) => run(stack.commands.lintFile.replaceAll('{file}', file), cwd);
{
  const t0 = Date.now();
  const r = lintOne('src/app/api.py', good);
  if (r.code !== 0) fail(`lintFile failed on good src/app/api.py\n${tail(r.out)}`);
  else ok(`lintFile: good file passes (${Date.now() - t0} ms)`);
}
const byTag = (file, tag) => run(stack.commands.testByTag.replaceAll('{file}', file).replaceAll('{tag}', tag), good);
{
  const hit = byTag('tests/test_api.py', 'ITEMS-1.1');
  if (hit.code !== 0 || !/1 passed, \d+ deselected/.test(hit.out)) fail(`testByTag did not run exactly one test\n${tail(hit.out, 5)}`);
  else ok('testByTag: runs exactly the tagged test');
  const miss = byTag('tests/test_api.py', 'NOPE-9.9');
  if (miss.code !== 5) fail(`testByTag on an unknown tag exited ${miss.code}, want 5`);
  else ok('testByTag: unknown tag exits 5');
}
for (const f of walk(path.join(good, 'scripts')).filter((x) => x.endsWith('.py'))) {
  const out = path.join(work, `script-${path.basename(f)}.out`);
  fs.rmSync(out, { force: true });
  const r = run(`uv run --script scripts/${f} ${JSON.stringify(out)}`, good);
  if (r.code !== 0 || !fs.existsSync(out)) fail(`script smoke test failed: scripts/${f}\n${tail(r.out)}`);
  else ok(`script: scripts/${f} runs with its own inline metadata`);
}

// 4. Bad fixtures: read expectations.
const badRoot = path.join(here, 'fixtures', 'bad');
const expect = new Map();
for (const f of walk(badRoot)) {
  const first = fs.readFileSync(path.join(badRoot, f), 'utf8').split('\n')[0];
  const m = first.match(/^# expect: (.+)$/);
  const want = m ? m[1].split(' + ').map((x) => x.trim()) : [];
  if (!want.length || want.some((w) => !/^(typecheck|lint|pattern|test|coverage) \S/.test(w))) {
    fail(`bad/${f}: first line must be "# expect: <step> <id>"`);
    continue;
  }
  expect.set(f, want);
}
const isRuntime = (w) => /^(test|coverage) /.test(w);

// 5. Static steps on good + bad together: each file must report exactly its expected set.
const bad = project('bad', ['good', 'bad']);
const found = new Map();
const add = (file, id) => {
  const k = path.relative(bad, path.resolve(bad, file)).split(path.sep).join('/');
  if (!found.has(k)) found.set(k, new Set());
  found.get(k).add(id);
};
{
  const tc = run('uv run ty check --output-format concise', bad);
  for (const line of tc.out.split('\n')) {
    const m = line.match(/^(.+?):\d+:\d+: (?:error|warning)\[([\w-]+)\]/);
    if (m) add(m[1], `typecheck ${m[2]}`);
  }
  const rf = run('uv run ruff check --output-format json .', bad);
  try { for (const d of JSON.parse(rf.stdout)) add(d.filename, `lint ${d.code ?? 'syntax'}`); }
  catch { fail(`ruff did not return JSON:\n${tail(rf.out)}`); }
  const fm = run('uv run ruff format --check .', bad);
  for (const line of fm.out.split('\n')) {
    const m = line.match(/^Would reformat: (.+)$/) ?? line.match(/^\s*--> (.+?):\d+:\d+/);
    if (m) add(m[1].trim(), 'lint format');
  }
  const sg = run('uv run ast-grep scan --json=stream', bad);
  for (const line of sg.stdout.split('\n').filter(Boolean)) {
    try { const d = JSON.parse(line); add(d.file, `pattern ${d.ruleId}`); } catch { /* summary line */ }
  }
}
for (const f of walk(path.join(here, 'fixtures', 'good'))) {
  if (found.has(f)) fail(`good/${f} reported ${[...found.get(f)].join(', ')} in the bad run`);
}
let passed = 0;
let staticCount = 0;
for (const [f, want] of [...expect].sort()) {
  const wantStatic = want.filter((w) => !isRuntime(w)).sort();
  const got = [...(found.get(f) ?? [])].sort();
  if (!want.some(isRuntime)) staticCount++;
  if (got.join('|') === wantStatic.join('|')) { if (!want.some(isRuntime)) passed++; continue; }
  fail(`bad/${f}: want [${wantStatic.join(', ') || 'nothing static'}] got [${got.join(', ') || 'nothing'}]`);
}
ok(`bad: ${passed}/${staticCount} static fixtures fail with exactly the expected diagnostics`);
{
  const r = lintOne('src/app/subprocess_timeout.py', bad);
  if (r.code === 0 || !r.out.includes('subprocess-needs-timeout')) fail('lintFile did not fail on bad src/app/subprocess_timeout.py');
  else ok('lintFile: bad file fails');
}

// 6. Run-time fixtures, one at a time on a clean copy of the good project.
const rt = project('runtime', ['good']);
let rtPassed = 0;
const runtime = [...expect].filter(([, w]) => w.some(isRuntime)).sort();
for (const [f, want] of runtime) {
  const dest = path.join(rt, f);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(path.join(badRoot, f), dest);
  let good1 = true;
  for (const w of want.filter(isRuntime)) {
    const [step, ...rest] = w.split(' ');
    const text = rest.join(' ');
    const cmd = step === 'test' ? `${stack.commands.test} ${f}` : stack.commands.coverage;
    const r = run(cmd, rt);
    if (r.code === 0 || !r.out.includes(text)) {
      good1 = false;
      fail(`bad/${f}: "${cmd}" should fail printing "${text}" (exit ${r.code})\n${tail(r.out, 15)}`);
    }
  }
  fs.rmSync(dest);
  if (good1) rtPassed++;
}
ok(`bad: ${rtPassed}/${runtime.length} run-time fixtures fail the test run as expected`);

// 7. Install guard: dependency changes uv must refuse.
const cases = JSON.parse(fs.readFileSync(path.join(here, 'fixtures', 'install.json'), 'utf8'));
const pp = path.join(rt, 'pyproject.toml');
const lockFile = path.join(rt, 'uv.lock');
const ppText = fs.readFileSync(pp, 'utf8');
const lockText = fs.readFileSync(lockFile, 'utf8');
let instPassed = 0;
for (const c of cases) {
  fs.writeFileSync(pp, ppText.replace(depsLine, `dependencies = [${[...deps, c.dependency].map((d) => JSON.stringify(d)).join(', ')}]`));
  const cmd = c.step === 'install' ? stack.commands.install : 'uv lock';
  const r = run(cmd, rt);
  if (r.code === 0 || !r.out.includes(c.expect)) fail(`install guard "${c.name}": "${cmd}" should fail printing "${c.expect}" (exit ${r.code})\n${tail(r.out, 8)}`);
  else instPassed++;
  fs.writeFileSync(pp, ppText);
  fs.writeFileSync(lockFile, lockText);
}
ok(`install guard: ${instPassed}/${cases.length} dependency changes refused`);

if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
console.log('\nPASS');
