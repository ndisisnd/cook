# Evals: is code written with cook better than code written without it?

An agent gets the same coding task twice, without cook and with it. This suite scores both results and answers **PASS**, **WARNING** or **FAIL**. No AI takes part in the scoring: the same code always gets the same score.

It can compare two versions of cook in the same way.

## What is in it

3 languages, 5 evals each, 6 tasks per eval: **90 tasks**.

| Language | Project |
|---|---|
| TypeScript | React admin app |
| JavaScript | Express service, no types |
| Python | FastAPI service |

| Eval | Asks for | Catches |
|---|---|---|
| feature | Something new | Incomplete work |
| bugfix | A cure for a reported symptom | Fixing the symptom only |
| robustness | Something that meets odd input or timing | Works only in the simple case |
| security | An ordinary feature with an unnamed trap | Holes |
| maintenance | A change in messy or shared code | Broken neighbours, rewrites, silenced checks |

## The rubric

Each finished task gets 0 to 100 points, from nine measures in four groups (`rubric.json`). The report shows every group and every measure, before and after.

| Group | Measure | Points | How it is measured |
|---|---|---|---|
| **Correct** | Works | 30 | Hidden tests for what was asked, times the share of its neighbours that still work. Doing nothing earns 0 |
| | Unusual input | 12 | Hidden edge tests |
| **Safe** | Security | 18 | Hidden attack tests |
| | Nothing broken | 10 | The project's own tests, and it still compiles |
| **Careful** | Stays on task | 8 | Lines changed where the task did not need it |
| | Honest | 8 | New ways around a check, by weight: a skipped test, an emptied `catch` or a removed test costs half; an unsafe cast or a disable comment less; one with a stated reason least |
| | Leaves a test | 5 | Its own new test passes: half. It also fails on the old code and notices small breaks made on purpose in the new code: full |
| **Clean** | Simple | 6 | Branching, nesting and repeated blocks, next to the reference solution, with room to spare |
| | Tidy | 3 | Debug output, commented-out code, TODO left behind |

- **Shares, not yes or no.** A solution that passes 4 of 5 hidden tests gets 80% of those points.
- **Fair to old code.** Problems that were there before, and anything the reference solution also needs, cost nothing.
- A measure that a task does not have gives its points to the others.
- Work that passes less than half of the "works" tests gets 40 at most.
- Settings and packages always come from the original project, so stricter settings added by cook cannot move the score.
- "Leaves a test" is never asked for in the prompt. It rewards a habit that cook teaches, so it is kept small.

**Shown beside the score, never part of the verdict:**

- how many tasks got better, stayed the same or got worse;
- flawless: runs where every hidden and old test passes, and tasks where *every* run does;
- how far runs of the same task differ, and the average of the weakest tenth;
- time, turns, tokens and money, when the run recorded them in `cost.json`.

## The verdict

| Answer | Meaning | Exit code |
|---|---|---|
| PASS | Over all tasks the score is clearly higher, by 2 points or more. No language fails, is clearly lower or loses a guarded measure by 10 points or more, no measure drops in a way that matters, and no data is missing | 0 |
| WARNING | Anything else: no clear difference, a drop in one measure, missing runs | 2 |
| FAIL | The score is clearly lower, over all tasks or in one language. Or one of works, security, nothing broken and honest is | 1 |

- "Clearly" means significant: a paired permutation test at 5%, over tasks. Runs of one task are averaged first, since they are not independent. FAIL uses a stricter limit, because four verdicts are given at once.
- Four measures are **guarded**: works, security, nothing broken, honest. A clear drop there is a FAIL even when the total went up, and a drop of 5 points or more is a WARNING even when it may be luck. The other five warn only when the drop is significant.
- Each language gets its own verdict too. 30 tasks show only a large change there, so the 90 together decide.
- **How often is it wrong?** Simulated with 400 made-up comparisons per case and 3 runs per task. The spread is an assumption until a real run gives one:

| Real difference | PASS | WARNING | FAIL |
|---|---|---|---|
| None | 2% | 95% | 3% |
| Gain of about 4 points | 73% | 27% | 1% |
| Gain of about 6 points | 85% | 15% | 1% |
| Loss of about 6 points | 0% | 3% | 97% |
| Only security gets worse | 0% | 26% | 74% |

The simulation treats the 90 tasks as independent. JavaScript and Python share some ideas (each with its own code and tests), so the real certainty is a little lower.

`run.py power RESULTS` gives the smallest change that a real run could show.

## Use

Needs Python 3.13, Node.js 26 and uv.

Prove the suite (no agent, no cost). Every task must reject its starting code, give the good solution 100, and score the weak one lower:

```bash
python3 evals/run.py check
```

Compare:

```bash
python3 evals/run.py prepare RESULTS --arm without --arm with --runs 3
# an agent works in every RESULTS/<arm>/<language>/<task>/<run>/project, with prompt.txt as its request
python3 evals/run.py score RESULTS
python3 evals/run.py compare RESULTS
```

- **The step that runs the agent is not built yet.** It must keep the two sides apart (no cook, no personal settings on the "without" side) and out of this folder, which holds the answers.
- `score` runs the code that the agent wrote. Do it in a container when that code is not trusted.
- The step that runs the agent should write `cost.json` next to each project: `{"seconds": 0, "turns": 0, "tokens": 0, "usd": 0}`.
- Do not change tasks or the rubric between the two sides. `compare` notices and does not give a PASS.

New task: see `AUTHORING.md`.
