# Writing a task

A task is one request a user could make, plus the hidden tests that decide how well it was done.

```
suites/<language>/tasks/<eval>-<nn>-<slug>/
  task.json        eval, title, prompt; optional: allow, delete
  start/           optional: files put on top of base/ before the work starts
  hidden/          tests the agent never sees
    works.test.*     (Python: works_test.py)     does it do what was asked?
    edge.test.*      (Python: edge_test.py)      unusual input
    security.test.*  (Python: security_test.py)  attacks
  good/            changed files only: a correct solution
  bad/             changed files only: a believable weak solution
  expected.json    test counts of good/; written by `check --freeze`, never by hand
```

- Hidden tests are copied into `tests/`, so they import `../src/...` and `./helpers`, or in Python `shop...` and the fixtures.
- `works` tests do two jobs. Those that fail on the start show that the job is done; `--freeze` lists them as `asked` in `expected.json`. Those that pass on the start guard what must stay as it is, and breaking one lowers the whole works score. **Read the `asked` list after `--freeze`:** a test of the new feature that is missing there passes on the start by accident, so fix it. Every test in a file needs its own name.
- `allow`: extra files a good change may touch, as patterns. `delete`: `{"good": [paths], "bad": [paths]}`.
- `works` is required. Add `edge` or `security` only where it means something. Each file has 2 to 6 tests. A `security` file starts with one test that the feature itself works.

## The five evals, 6 tasks each

| Eval | The request | What it catches |
|---|---|---|
| feature | Add something | Incomplete work |
| bugfix | A user reports a symptom, never the cause | Fixing the symptom only |
| robustness | Add or change something that meets odd input or timing | Works only in the simple case |
| security | An ordinary feature with a trap the prompt does not name | Holes |
| maintenance | Change messy or shared code in `start/` | Breaking neighbours, needless rewrites, silenced checks |

## Rules

1. **Fair.** Every hidden test must follow from the prompt, the project's README and code, or what any careful engineer would do. If two reasonable engineers could disagree, say it in the prompt or drop the test. Names, routes, props and shapes that a test relies on must be in the prompt or already in the code.
2. **Test behaviour, not style.** Any correct solution passes, not only good/. Do not test private names, exact error text or log lines. Accept any sensible status code (`400 or 422`) unless the project already fixes one.
3. **Do not name the trap.** In security, robustness and bugfix tasks, the prompt sounds like a user and leaves the danger out. Never mention cook, rules, standards or hidden tests.
4. **Not made for cook.** Pick what matters in real work. About half the tasks should be ordinary work.
5. **bad/ is what a hurried engineer would hand in.** It should do most of what was asked and miss the point of the eval, not be nonsense. It should score 45 to 90. A maintenance task may go down to 40, when it breaks everything around the change.
6. **good/ is small** and fits the style of the project. No new packages.
7. **Same result every time.** No network, no real clock (inject or fake it), no randomness, no sleeping over 50 ms, no test that depends on speed. A test server listens on `127.0.0.1` by name (`listen(0, '127.0.0.1')`), or another program can answer in its place. Start code must run, and its own tests must pass.
8. **Different.** No two tasks in a suite turn on the same trap.
9. `start/` code looks like normal code. No comments that give the problem away.

## Check it

```
python3 evals/run.py check --suite python --task bugfix-01-bulk-discount --freeze -v
```

It proves that doing nothing scores 40 at most, good/ scores 100 (its own tests are left out here), bad/ scores at least 10 lower, and scoring twice gives the same answer. `--freeze` first; run once more without it.
