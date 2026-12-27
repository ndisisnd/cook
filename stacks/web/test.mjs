#!/usr/bin/env node
// Proves the web stack: installs stack.json devDependencies, copies the stack
// files into a scratch project the way an installer would, then checks that
// fixtures/good passes every command and each fixtures/bad file fails with
// exactly the diagnostics named on its first line
// ("// expect: <step> <id>", several joined by " + " when one defect trips two tools).
// It also runs the browser test (fixtures/e2e) and installs its browser with commands.e2eSetup.
// All of it runs twice: for a TypeScript project, and for a project with only JavaScript
// (stack.json "javascript", fixtures/javascript).
// Plain Node, no dependencies. Usage: node stacks/web/test.mjs [--keep]
import { execSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

const here = import.meta.dirname;
const work = path.join(here, '.work');
const keep = process.argv.includes('--keep');
// Scratch projects live in a folder of their own per run, so concurrent runs never
// share files. Removed when the run ends (pass or fail) unless --keep is given.
fs.mkdirSync(work, { recursive: true });
const runDir = fs.mkdtempSync(path.join(work, 'run-'));
process.on('exit', () => {
  if (keep) console.log(`work folder kept: ${runDir}`);
  else fs.rmSync(runDir, { recursive: true, force: true });
});
const stack = JSON.parse(fs.readFileSync(path.join(here, 'stack.json'), 'utf8'));
const failures = [];
const fail = (msg) => failures.push(msg);

// The two kinds of project. Each installs its own packages, so "without" is proven too.
const without = new Set(stack.javascript.without);
const variants = [
  {
    label: '', ts: 'ts', tsx: 'tsx', steps: ['typecheck', 'lint', 'test', 'coverage'],
    fixtures: path.join(here, 'fixtures'), deps: path.join(work, 'deps'), devDependencies: stack.devDependencies,
    files: stack.files, testFiles: stack.testFiles, e2eFiles: stack.e2eFiles,
  },
  {
    label: 'javascript, ', ts: 'js', tsx: 'jsx', steps: ['lint', 'test', 'coverage'],
    fixtures: path.join(here, 'fixtures', 'javascript'), deps: path.join(work, 'deps-javascript'),
    devDependencies: Object.fromEntries(Object.entries(stack.devDependencies).filter(([name]) => !without.has(name))),
    files: stack.javascript.files, testFiles: stack.javascript.testFiles, e2eFiles: stack.javascript.e2eFiles,
  },
];

function run(cmd, cwd) {
  const env = { ...process.env, PATH: `${path.join(cwd, 'node_modules', '.bin')}${path.delimiter}${process.env.PATH}`, NO_COLOR: '1', FORCE_COLOR: '0' };
  const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout };
}

function prove(v) {
  // 1. Install devDependencies (cached by hash of the dependency list).
  const pkg = { name: 'cook-web-stack-test', private: true, type: 'module', devDependencies: v.devDependencies };
  const pkgText = JSON.stringify(pkg, null, 2);
  const stamp = createHash('sha256').update(pkgText).digest('hex');
  const stampFile = path.join(v.deps, '.stamp');
  if (!fs.existsSync(stampFile) || fs.readFileSync(stampFile, 'utf8') !== stamp) {
    fs.rmSync(v.deps, { recursive: true, force: true });
    fs.mkdirSync(v.deps, { recursive: true });
    fs.writeFileSync(path.join(v.deps, 'package.json'), pkgText);
    console.log(`Installing stack devDependencies${v.label && ' for JavaScript'}…`);
    execSync('npm install --no-audit --no-fund --loglevel=error', { cwd: v.deps, stdio: 'inherit' });
    fs.writeFileSync(stampFile, stamp);
  }

  // 2. Build a scratch project from the manifest.
  function project(name, fixtureDirs) {
    const dir = path.join(runDir, v.tsx, name);
    fs.rmSync(dir, { recursive: true, force: true });
    fs.mkdirSync(path.join(dir, 'src'), { recursive: true });
    fs.writeFileSync(path.join(dir, 'package.json'), pkgText);
    fs.symlinkSync(path.join(v.deps, 'node_modules'), path.join(dir, 'node_modules'), 'dir');
    for (const { from, to } of v.files) {
      const src = path.join(here, from);
      if (!fs.existsSync(src)) { fail(`missing stack file: ${from}`); continue; }
      const dest = path.join(dir, to);
      fs.mkdirSync(path.dirname(dest), { recursive: true });
      fs.copyFileSync(src, dest);
    }
    for (const fd of fixtureDirs) {
      for (const f of fs.readdirSync(path.join(v.fixtures, fd))) {
        fs.copyFileSync(path.join(v.fixtures, fd, f), path.join(dir, 'src', f));
      }
    }
    // Tools that run in Node, outside src/.
    const tools = path.join(v.fixtures, 'scripts');
    if (fs.existsSync(tools)) fs.cpSync(tools, path.join(dir, 'scripts'), { recursive: true });
    return dir;
  }

  // 3. Config files carry the stack header (R8).
  for (const { from } of v.files) {
    if (from.endsWith('.md') || !fs.existsSync(path.join(here, from))) continue;
    const head = fs.readFileSync(path.join(here, from), 'utf8').split('\n')[0];
    if (!head.includes(`cook ${stack.name} stack ${stack.version}`)) fail(`${from}: first line must name "cook ${stack.name} stack ${stack.version}"`);
  }

  // 4. Good fixtures pass every command.
  const good = project('good', ['good']);
  for (const step of v.steps) {
    const r = run(stack.commands[step], good);
    if (r.code !== 0) fail(`good: "${stack.commands[step]}" exited ${r.code}\n${r.out.trim().split('\n').slice(-40).join('\n')}`);
    else console.log(`ok   ${v.label}good: ${step}`);
  }

  // 4b. testFiles globs match every test fixture; lintFile checks one file.
  const testFixtures = fs.readdirSync(path.join(v.fixtures, 'good')).filter((f) => /\.test\.\w+$/.test(f)).map((f) => `src/${f}`);
  const globbed = new Set(v.testFiles.flatMap((g) => fs.globSync(g, { cwd: good })));
  for (const f of testFixtures) if (!globbed.has(f)) fail(`testFiles does not match ${f}`);
  // Vitest runs the same files: one it does not find would pass without a message.
  const listed = run('vitest list --filesOnly', good).stdout.split('\n').map((l) => l.trim()).filter((l) => l.startsWith('src/')).sort();
  if (listed.join('|') !== [...testFixtures].sort().join('|')) fail(`vitest runs [${listed.join(', ')}], want [${testFixtures.join(', ')}]`);
  const lintOne = (file, cwd) => run(stack.commands.lintFile.replaceAll('{file}', file), cwd);
  const t0 = Date.now();
  const okFile = lintOne(`src/counter.${v.tsx}`, good);
  const ms = Date.now() - t0;
  if (okFile.code !== 0) fail(`lintFile failed on good/counter.${v.tsx}\n${okFile.out.slice(0, 2000)}`);
  else console.log(`ok   ${v.label}lintFile: good file passes (${ms} ms)`);

  // 5. Each bad fixture fails with exactly its expected diagnostic.
  const bad = project('bad', ['good', 'bad']);
  const found = new Map(); // file -> Set("step id")
  const add = (file, id) => { const k = path.basename(file); if (!found.has(k)) found.set(k, new Set()); found.get(k).add(id); };

  const tc = v.steps.includes('typecheck') ? run(stack.commands.typecheck, bad).out : '';
  for (const line of tc.split('\n')) {
    const m = line.match(/^(.+?)\(\d+,\d+\): error (TS\d+)/) ?? line.match(/^(.+?):\d+:\d+ - error (TS\d+)/);
    if (m) add(m[1], `typecheck ${m[2]}`);
  }
  const lint = run(`${stack.commands.lint} --format json`, bad);
  let results = [];
  try { results = JSON.parse(lint.stdout); } catch { fail(`lint did not return JSON:\n${lint.out.slice(0, 2000)}`); }
  // ESLint reports unused disable directives (reportUnusedDisableDirectives) without a rule id.
  const lintId = (m) => m.ruleId ?? (m.message.startsWith('Unused eslint-disable directive') ? 'unused-disable-directive' : `fatal: ${m.message}`);
  for (const r of results) for (const m of r.messages) add(r.filePath, `lint ${lintId(m)}`);

  const badOne = lintOne(`src/no-eval.${v.ts}`, bad);
  if (badOne.code === 0 || !badOne.out.includes('no-eval')) fail('lintFile did not fail on bad/no-eval');
  else console.log(`ok   ${v.label}lintFile: bad file fails`);

  for (const f of fs.readdirSync(path.join(v.fixtures, 'good'))) {
    if (found.has(f)) fail(`good/${f} reported ${[...found.get(f)].join(', ')} in the bad run`);
  }
  const badFiles = fs.readdirSync(path.join(v.fixtures, 'bad')).sort();
  let passed = 0;
  for (const f of badFiles) {
    const first = fs.readFileSync(path.join(v.fixtures, 'bad', f), 'utf8').split('\n')[0];
    const m = first.match(/^\/\/ expect: (.+)$/);
    const want = m ? m[1].split(' + ').map((x) => x.trim()).sort() : [];
    if (!want.length || want.some((w) => !/^(typecheck|lint) \S+$/.test(w))) { fail(`bad/${f}: first line must be "// expect: <step> <id>"`); continue; }
    const got = [...(found.get(f) ?? [])].sort();
    if (got.join('|') === want.join('|')) { passed++; continue; }
    fail(`bad/${f}: want [${want.join(', ')}] got [${got.join(', ') || 'nothing'}]`);
  }
  console.log(`ok   ${v.label}bad: ${passed}/${badFiles.length} fail with the expected diagnostic only`);

  // 6. Browser test: exits 0 in an empty project, passes on a working page, and fails for the faults it must catch.
  const setup = run(stack.commands.e2eSetup, good);
  if (setup.code !== 0) fail(`e2eSetup exited ${setup.code}\n${setup.out.slice(-2000)}`);
  const e2e = project('e2e', []);
  const main = `main.${v.tsx}`;
  const spec = `journey.spec.${v.ts}`;
  const wantE2e = (name, ok, text = '') => {
    const r = run(stack.commands.e2e, e2e);
    if ((r.code === 0) === ok && r.out.includes(text)) console.log(`ok   ${v.label}e2e: ${name}`);
    else fail(`e2e, ${name}: want ${ok ? 'exit 0' : 'a failure'}${text && ` with "${text}"`}, got exit ${r.code}\n${r.out.slice(-2000)}`);
  };
  wantE2e('empty project exits 0', true);

  const fromE2e = (f, to) => {
    fs.mkdirSync(path.dirname(path.join(e2e, to)), { recursive: true });
    fs.copyFileSync(path.join(v.fixtures, 'e2e', f), path.join(e2e, to));
  };
  const swap = (file, from, to) => {
    const p = path.join(e2e, file);
    const before = fs.readFileSync(p, 'utf8');
    if (!before.includes(from)) fail(`fixtures: ${file} no longer contains ${from}`);
    fs.writeFileSync(p, before.replace(from, to));
    return () => fs.writeFileSync(p, before);
  };
  for (const f of fs.readdirSync(path.join(v.fixtures, 'good'))) fs.copyFileSync(path.join(v.fixtures, 'good', f), path.join(e2e, 'src', f));
  fromE2e('index.html', 'index.html');
  fromE2e(main, `src/${main}`);
  wantE2e('app with no browser test yet exits 0', true);
  fromE2e(spec, `e2e/${spec}`);
  for (const step of v.steps.filter((x) => x !== 'coverage')) {
    const r = run(stack.commands[step], e2e);
    if (r.code !== 0) fail(`e2e project: ${step} exited ${r.code}\n${r.out.slice(-2000)}`);
    else if (step === 'test' && r.out.includes('journey.spec')) fail('vitest ran the browser test');
    else console.log(`ok   ${v.label}e2e project: ${step}`);
  }
  const matched = (globs) => globs.flatMap((g) => fs.globSync(g, { cwd: e2e }));
  const e2eMatched = matched(v.e2eFiles);
  if (!e2eMatched.includes(`e2e/${spec}`)) fail('e2eFiles does not match the browser test');
  const unit = new Set(matched(v.testFiles));
  for (const f of e2eMatched) if (unit.has(f)) fail(`${f} matches both testFiles and e2eFiles`);

  wantE2e('working page passes', true, '1 passed');
  let undo = swap(`src/${main}`, '<Counter label="Clicks" />', '<><Counter label="Clicks" /><div style={{ position: \'fixed\', inset: 0 }} /></>');
  wantE2e('covered button fails', false, 'intercepts pointer events');
  undo();
  undo = swap(`e2e/${spec}`, "test('a visitor", "test.only('a visitor");
  wantE2e('test.only fails', false, 'forbidOnly');
  undo();
  // Only types can show a missing await, so a JavaScript project gets a SKILL.md rule instead.
  if (v.steps.includes('typecheck')) {
    undo = swap(`e2e/${spec}`, '  await page.getByRole', '  page.getByRole');
    if (!lintOne(`e2e/${spec}`, e2e).out.includes('no-floating-promises')) fail('lint did not report a missing await in a browser test');
    undo();
  }
}

for (const v of variants) {
  const before = failures.length;
  prove(v);
  for (let i = before; i < failures.length; i++) failures[i] = v.label + failures[i];
}

if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
console.log('\nPASS');
