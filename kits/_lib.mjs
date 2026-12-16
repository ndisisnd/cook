// Shared helpers for kits/<shelf>/check.mjs. Plain Node 26, no dependencies.
// A kit check installs kit.json devDependencies into a work folder outside the
// repo (KITS_WORK, default <tmpdir>/cook-kits), copies the kit's config files
// and samples into scratch projects, runs the tools, and asserts:
//   - every good sample passes every step;
//   - every bad sample reports exactly the diagnostics named on its first line
//     ("expect: <step> <id>", several joined by " + "), inside the file's own
//     comment syntax (// … , /* … */ or # …).
import { execSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export function kit(dir) {
  const spec = JSON.parse(fs.readFileSync(path.join(dir, 'kit.json'), 'utf8'));
  const work = path.join(process.env.KITS_WORK ?? path.join(os.tmpdir(), 'cook-kits'), spec.name);
  const deps = path.join(work, 'deps');
  const failures = [];
  const pkg = { name: `cook-kit-${spec.name}`, private: true, type: 'module', engines: spec.engines,
    devDependencies: spec.devDependencies, overrides: spec.overrides };
  const pkgText = JSON.stringify(pkg, null, 2);

  function install() {
    const stamp = createHash('sha256').update(pkgText).digest('hex');
    const stampFile = path.join(deps, '.stamp');
    if (fs.existsSync(stampFile) && fs.readFileSync(stampFile, 'utf8') === stamp) return;
    fs.rmSync(deps, { recursive: true, force: true });
    fs.mkdirSync(deps, { recursive: true });
    fs.writeFileSync(path.join(deps, 'package.json'), pkgText);
    console.log(`Installing ${spec.name} kit devDependencies into ${deps}…`);
    execSync('npm install --no-audit --no-fund --loglevel=error', { cwd: deps, stdio: 'inherit' });
    fs.writeFileSync(stampFile, stamp);
  }

  // A scratch project: package.json, linked node_modules, kit config files, then samples.
  function project(name, copies) {
    const out = path.join(work, name);
    fs.rmSync(out, { recursive: true, force: true });
    fs.mkdirSync(out, { recursive: true });
    fs.writeFileSync(path.join(out, 'package.json'), pkgText);
    fs.symlinkSync(path.join(deps, 'node_modules'), path.join(out, 'node_modules'), 'dir');
    for (const f of spec.files ?? []) fs.copyFileSync(path.join(dir, f), path.join(out, f));
    for (const [from, to] of copies) fs.cpSync(path.join(dir, from), path.join(out, to), { recursive: true });
    return out;
  }

  function run(cmd, cwd) {
    const env = { ...process.env, PATH: `${path.join(cwd, 'node_modules', '.bin')}${path.delimiter}${process.env.PATH}`,
      NO_COLOR: '1', FORCE_COLOR: '0', NEXT_TELEMETRY_DISABLED: '1' };
    const r = spawnSync(cmd, { cwd, env, shell: true, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
    return { code: r.status, out: `${r.stdout}${r.stderr}`, stdout: r.stdout };
  }

  // "expect:" line of a sample, as a sorted list of "<step> <id>".
  function expected(file) {
    const first = fs.readFileSync(file, 'utf8').split('\n')[0];
    const m = first.match(/expect:\s*(.+?)\s*(\*\/)?$/);
    return m ? m[1].split(' + ').map((x) => x.trim()).sort() : [];
  }

  // Compare found diagnostics (Map basename -> Set) with each bad sample's expect line.
  function assertBad(found, badFiles, goodFiles = []) {
    for (const g of goodFiles) {
      const k = path.basename(g);
      if (found.has(k)) failures.push(`good/${k} reported ${[...found.get(k)].join(', ')}`);
    }
    let passed = 0;
    for (const f of badFiles) {
      const want = expected(f);
      const got = [...(found.get(path.basename(f)) ?? [])].sort();
      if (!want.length) { failures.push(`bad/${path.basename(f)}: first line needs "expect: <step> <id>"`); continue; }
      if (got.join('|') === want.join('|')) { passed++; console.log(`ok bad/${path.basename(f)}: ${want.join(' + ')}`); continue; }
      failures.push(`bad/${path.basename(f)}: want [${want.join(', ')}] got [${got.join(', ') || 'nothing'}]`);
    }
    console.log(`ok bad: ${passed}/${badFiles.length} fail with the expected diagnostic only`);
  }

  const add = (found, file, id) => {
    const k = path.basename(file);
    if (!found.has(k)) found.set(k, new Set());
    found.get(k).add(id);
  };

  // ESLint/Stylelint JSON output -> found map.
  function collectJson(found, step, text, ruleKey) {
    let results;
    try { results = JSON.parse(text); } catch { failures.push(`${step} did not return JSON:\n${text.slice(0, 2000)}`); return; }
    for (const r of results) {
      for (const m of r.messages ?? r.warnings ?? []) add(found, r.filePath ?? r.source, `${step} ${m[ruleKey] ?? `fatal: ${m.message ?? m.text}`}`);
    }
  }

  function done() {
    if (failures.length) { console.error(`\nFAIL (${failures.length})\n- ${failures.join('\n- ')}`); process.exit(1); }
    console.log(`\nPASS ${spec.name} kit`);
  }

  const list = (sub) => fs.readdirSync(path.join(dir, sub)).sort().map((f) => path.join(dir, sub, f));
  return { spec, work, install, project, run, expected, assertBad, add, collectJson, done, failures, list };
}
