# Setup protocol (v1.9.0)

Read this only when running `/cook --setup`, a setup request, or `update` / `status` on a set-up repo. `S` = `python3 <cook>/scripts/cook_stack.py`.

## 1. Read the project's own rules first

- Read `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude/rules/*` (you usually have them in context already). Never edit them.
- Turn stated tool preferences into a prefs file (`--prefs <file>` or inline JSON). Only preferences about checking tools: linter, formatter, type checker, tests, hooks, package manager.
  `{"prefsVersion": 1, "prefs": [{"part": "*", "piece": "lint", "want": "biome", "source": "CLAUDE.md:12", "text": "use Biome"}]}`
  `want`: `off`, `keep`, `cook`, or a tool name. Never write a pref that turns a `floor.*` piece off.

## 2. Pick the mode

- **Recommended (default).** `S setup --project <dir> [--prefs …]`. cook fills every row.
- **Custom.** Only when the user asks ("custom setup", "let me choose", `--custom`). See section 4.

## 3. Recommended mode

1. Rust, Kotlin or Android part: the dry run already runs the project's own build code. If the user may not trust the repo, ask first.
   Run the dry run. Show the table to the user. In chat, draw it as a markdown table from `--json` (`rows`), copying every row and value exactly. Never drop, merge or reword a row.
2. Ask only about rows whose Choice is `ASK` (at most about 5). For each one, offer "Take the recommendation" first, then "Keep mine". Say what the user's setting is, what cook recommends, and what changes.
3. Turn the answers into flags and run the dry run again:
   - `--off <piece>` (every part) or `--off <part>:<piece>`, comma-separated.
   - `--use-cook <diffKey|piece|kit:name>` only when the user said to use cook's setting.
4. Repeat until the user approves, then rerun the same command with `--apply`.

## 4. Custom mode (menu)

1. `S setup --project <dir> --custom --menu --json`. The menu is under the `menu` key. It holds `parts` (options per piece, the recommended option marked) and `rounds` (questions pre-grouped to fit one question round: at most 4 questions with 4 options each).
2. Ask one round at a time. Nothing is pre-ticked. Mark cook's pick with "(Recommended)" and its one-line reason. Every round also offers "Use the recommendation for the rest".
3. When an answer turns off a piece another piece needs, say so before moving on (the menu lists `dependents`).
4. "Other": the user types a whole-project command. They can also give a per-file form containing `{file}`. Both are proven in the dry run.
5. Write the answers into a choices file and run `S setup --project <dir> --choices <file>`. Show the table exactly as in Recommended mode, then apply on yes.
   `{"choicesVersion": 1, "mode": "custom", "parts": {"api": {"start": "hybrid", "rest": "blank", "pieces": {"lint": "yours:ruff", "hook.stop": "off"}, "other": {"lint": {"command": "biome check .", "file": "biome check {file}"}}}, "web": "skip"}, "useCook": []}`
   `rest: "blank"` leaves unanswered pieces off. `rest: "recommended"` takes the recommendation for them.
6. To change one thing in a repo that is already set up, run `--custom --menu --json` again: `current` holds today's choices. Apply the new choices with `S update --project <dir> --choices <file>`.

## 5. Shell scripts

- When the dry run or `status` says "Shell scripts: N found, not checked", tell the user once and offer to turn the checks on. They work beside any stack, or with none.
- `python3 <cook>/scripts/cook_shell.py on --project <dir>` is a dry run: show it, then rerun with `--apply` on a yes. `off` removes it, `check` lists every problem, old ones too.
- If a tool is missing, show the install command. Never install it unasked.

## 6. Rules that always hold

- Never set anything up unasked. Never `--apply` without the user's yes to the table shown.
- Security floor rules (`floor.*`) are turned off only when the user names the rule themselves. Never suggest it, and never put it in a pref. `status` always lists floor rules that are off.
- Never pass `--use-cook` unless the user said to use cook's setting for that row.
- The user's own configs and hooks win by default. Style differences are only reported (`S status --differences`), never asked.
- `update` keeps pieces the user turned off switched off. It shows new parts as their own table. Set one up only on a yes (`update --part <root>=<stack>`).
