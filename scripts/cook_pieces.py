#!/usr/bin/env python3
"""cook pieces model (v1.9.0): rows, choices, menu and the setup table.

A stack (pre-built or custom) is a list of named pieces (`types`, `lint`,
`format`, `tests`, `floor.<rule>`, `packages`, `packages.swap`, `gitignore`,
`hook.pre`, `guard.configs`, `hook.post`, `hook.stop`, `skill`, `release`,
plus one row per mobile kit). Each piece is one row of the setup table and one
choice for the user: ADD, KEEP, ASK, OFF or SKIP.

This module is pure: it reads the facts `cook_stack.py` gathered for each part
(see the v1.9.0 build contract, "Facts") and returns data and text. It runs no
command and writes no file. Reading a shipped `stacks/<name>/stack.json` (for
its `pieces` map and floor rule names) is the only disk access, and every
facts dict may carry `stackManifest` instead.

Public API
----------
  CATALOGUE                       options per stack / kind (data, not branches)
  piece_deps(manifest)            piece -> pieces it needs (any one on is enough)
  recommend(facts)                {"start", "reason", "short"}
  build_rows(facts, choices)      one row per piece, in table order
  build_all(facts_list, choices)  rows + differences for every part, ask cap per setup
  differences_rows(facts, rows)   {"ask": [...], "report": [...]}
  validate_choices(obj, facts_by_part) -> list[str]
  apply_choices(facts, choices)   (rows, errors)
  flags_to_choices(off, use_cook, parts, mode) -> choices
  merge_choices(base, over)       flags win over a choices file
  build_menu(facts_list)          Mode B menu (`setup --custom --menu --json`)
  render_table(rows, facts, width, diffs) / render_summary(all_rows)
  rows_json(facts_list, choices)  the data the table is drawn from
  selected(rows, diffs)           what cook_stack needs to filter its plan

Stdlib only.
"""
from __future__ import annotations

import json
import re
import shutil
import textwrap
from pathlib import Path

STACKS = Path(__file__).resolve().parent.parent / "stacks"

CHOICES = ("ADD", "KEEP", "ASK", "OFF", "SKIP")
STARTS = ("web", "python", "go", "rust", "kotlin", "custom", "hybrid", "blank")
PREBUILT = ("web", "python", "go", "rust", "kotlin")
ASK_CAP = 5
CORE = ("types", "lint", "format", "tests")
SLOT = {"types": "typecheck", "lint": "lint", "format": "format", "tests": "test"}
AFTER_FLOOR = ("packages", "packages.swap", "gitignore", "hook.pre", "guard.configs",
               "hook.post", "hook.stop", "skill", "release")
COOK_ONLY = ("packages", "packages.swap", "gitignore", "skill")   # pre-built pieces only
HOOK_EVENT = {"hook.pre": "PreToolUse", "guard.configs": "PreToolUse",
              "hook.post": "PostToolUse", "hook.stop": "Stop"}
# A user's Claude Code hook "does the same job" as cook's when its job is one of these.
SAME_JOB = {"hook.post": ("lint", "format", "typecheck"), "hook.stop": ("lint", "typecheck", "test"),
            "guard.configs": ("guard",)}
ASK_FIRST = ("packages.swap", "hook.post", "hook.stop", "guard.configs")
SEVERITY_RANK = {"security": 0, "correctness": 1, "clash": 2, "ask-first": 3}
ASK_SEVERITIES = ("security", "correctness", "clash")
D7_NOTE = "settings cook can't read; switched-off rules not flagged"
HIGH_RULE_COUNT, HIGH_RULE_SHARE = 50, 0.40
EMPTY = "—"

# Options per pre-built stack (cook's kit) and per part kind (what the menu can
# offer, plan "What the menu can offer"). Long labels come from stack.json
# `pieces[*].label` when present; `label` here is the short table form.
CATALOGUE = {
    "stacks": {
        "web": {
            "types": {"id": "cook:tsc", "label": "tsc (strict, TS 7)", "tool": "tsc"},
            "lint": {"id": "cook:eslint", "label": "ESLint (cook rules)", "tool": "ESLint"},
            "tests": {"id": "cook:vitest", "label": "Vitest + Testing Lib", "tool": "Vitest"},
        },
        "python": {
            "types": {"id": "cook:ty", "label": "ty (strict)", "tool": "ty"},
            "lint": {"id": "cook:ruff", "label": "Ruff (cook rules)", "tool": "Ruff"},
            "tests": {"id": "cook:pytest", "label": "pytest", "tool": "pytest"},
        },
        "go": {
            "types": {"id": "cook:go-vet", "label": "go vet", "tool": "go vet"},
            "lint": {"id": "cook:golangci", "label": "golangci-lint (cook config)", "tool": "golangci-lint"},
            "tests": {"id": "cook:go-test", "label": "go test", "tool": "go test"},
        },
        "rust": {
            "types": {"id": "cook:cargo-check", "label": "cargo check (part of Clippy)", "tool": "cargo check"},
            "lint": {"id": "cook:clippy", "label": "Clippy (cook lints)", "tool": "Clippy"},
            "tests": {"id": "cook:cargo-test", "label": "cargo test", "tool": "cargo test"},
        },
        "kotlin": {   # lint's label names the checks this project has (kotlin_checks)
            "types": {"id": "cook:kotlinc", "label": "Kotlin compiler", "tool": "Kotlin compiler"},
            "lint": {"id": "cook:kotlin-lint", "label": "Android Lint", "tool": "Android Lint"},
            "tests": {"id": "cook:gradle-test", "label": "Gradle test", "tool": "Gradle test"},
        },
    },
    "pieces": {
        "packages": "dev packages", "packages.swap": "TS 6 alias for ESLint",
        "gitignore": ".gitignore lines", "hook.pre": "guard config edits",
        "guard.configs": "guard your lint configs", "hook.post": "lint changed file",
        "hook.stop": "end-of-turn check", "skill": "cook rules for the agent",
        "release": "release check script",
    },
    "kinds": {
        "web": {"label": "this web framework", "noCook": "the web stack is built for React"}, "node": {"label": "Node.js"}, "python": {"label": "Python"},
        "go": {"label": "Go"},
        "rust": {"label": "Rust"},
        "flutter": {"label": "Flutter", "noCook": "cook has no Flutter stack; kits are offered"},
        "dart": {"label": "Dart", "noCook": "cook has no Dart stack; kits are offered"},
        "swift": {"label": "Swift", "noCook": "cook has no Swift stack; kits are offered",
                  "unavailable": {"types": "Xcode-only projects have no fast type check "
                                           "(xcodebuild build is offered, off)"}},
        "android": {"label": "Android", "noCook": "cook has no stack for Android apps in Java",
                    "unavailable": {"types": "Android Lint compiles the code too",
                                    "format": "no formatter unless ktlint is already set up"}},
        "jvm": {"label": "Kotlin or Java (Gradle)", "noCook": "cook has no Java stack",
                "unavailable": {"lint": "no linter unless ktlint or detekt is already set up",
                                "format": "no formatter unless ktlint is already set up"}},
        "react-native": {"label": "React Native",
                         "noCook": "the web stack doesn't fit React Native; built from your scripts"},
        "unknown": {"label": "this folder", "noCook": "no cook stack matches this folder"},
    },
}

FLOOR_LABELS = {
    "cors-wildcard-credentials": "CORS wildcard + cookies", "fastapi-debug-true": "FastAPI debug on",
    "fastapi-max-body-size": "request size limit", "jwt-decode-unverified": "unverified JWT",
    "subprocess-needs-timeout": "subprocess timeout", "subprocess-shell-true": "shell=True",
    "unsafe-deserialisation": "unsafe deserialisation",
    "dangerous-html-unsanitised": "unsafe HTML", "javascript-url": "javascript: URLs",
    "no-eval": "eval", "no-new-function": "new Function", "postmessage-wildcard": "postMessage '*'",
    "secret-in-vite-env": "secrets in Vite env", "token-in-web-storage": "tokens in web storage",
    "sql-string-building": "SQL built from strings", "exec-shell-c": "shell -c commands",
    "tls-insecure-skip-verify": "TLS checks off", "http-client-needs-timeout": "HTTP client timeout",
    "http-server-needs-timeouts": "HTTP server timeouts", "http-serve-no-timeouts": "http.ListenAndServe",
    "jwt-parse-unverified": "unverified JWT", "template-unescaped-variable": "template escaping off",
    "gorm-sql-string-building": "GORM SQL from strings",
    "command-shell-c": "shell -c commands", "tls-accept-invalid": "TLS checks off",
    "tls-trust-all": "TLS checks off", "weak-cipher": "weak encryption", "webview-js-bridge": "WebView bridge to app code",
    "jwt-signature-off": "unverified JWT", "cors-any-credentials": "CORS any site + cookies",
}

# Tool names in a command -> (option key, label). Task runners first: `npm run
# lint` is the script, whatever it wraps.
SCRIPT_RUNNER = re.compile(r"^(npm|pnpm|yarn|bun)(?: run)? ([\w:.\-]+)|^(make|task) ([\w:.\-]+)")
TOOLS = (
    (r"\bmypy\b", "mypy", "mypy"), (r"\bpyright\b", "pyright", "pyright"), (r"\bty\b", "ty", "ty"),
    (r"\bruff format\b", "ruff-format", "ruff format"), (r"\bruff\b", "ruff", "Ruff"),
    (r"\bblack\b", "black", "black"), (r"\bpytest\b", "pytest", "pytest"),
    (r"\btsc\b", "tsc", "tsc"), (r"\beslint\b", "eslint", "ESLint"), (r"\bbiome\b", "biome", "Biome"),
    (r"\boxlint\b", "oxlint", "oxlint"), (r"\bprettier\b", "prettier", "Prettier"),
    (r"\bvitest\b", "vitest", "Vitest"), (r"\bjest\b", "jest", "Jest"),
    (r"\bgolangci-lint\b", "golangci-lint", "golangci-lint"), (r"\bgo vet\b", "go-vet", "go vet"),
    (r"\bgofmt\b", "gofmt", "gofmt"), (r"\bgo build\b", "go-build", "go build"),
    (r"\bgo test\b", "go-test", "go test"), (r"\bcargo clippy\b", "clippy", "clippy"),
    (r"\bcargo fmt\b|\brustfmt\b", "rustfmt", "rustfmt"), (r"\bcargo check\b", "cargo-check", "cargo check"),
    (r"\bcargo test\b", "cargo-test", "cargo test"),
    (r"\bflutter analyze\b", "flutter-analyze", "flutter analyze"),
    (r"\bdart analyze\b", "dart-analyze", "dart analyze"), (r"\bdart format\b", "dart-format", "dart format"),
    (r"\bflutter test\b", "flutter-test", "flutter test"), (r"\bdart test\b", "dart-test", "dart test"),
    (r"\bswiftlint\b", "swiftlint", "SwiftLint"), (r"\bswift[- ]format\b", "swift-format", "swift-format"),
    (r"\bswift build\b", "swift-build", "swift build"), (r"\bswift test\b", "swift-test", "swift test"),
    (r"\bxcodebuild\b", "xcodebuild", "xcodebuild build"), (r"\bktlint\b", "ktlint", "ktlint"),
    (r"\bdetekt\b", "detekt", "detekt"), (r"\bgradlew?\b.*\blint\b", "gradle-lint", "Gradle lint"),
)
FORMATTER_KEYS = {"prettier": "prettier", "ruff format": "ruff-format", "biome": "biome",
                  "dart format": "dart-format", "swift-format": "swift-format", "black": "black"}

# Fallback piece map when a stack.json has no `pieces` (pre v1.9.0 manifests).
DEFAULT_PIECES = {
    "web": {"types": {"files": ["tsconfig.json"], "packages": ["@typescript/native", "@types/react",
                                                              "@types/react-dom"], "needs": ["packages"]},
            "lint": {"files": ["eslint.config.js"], "needs": ["packages"],
                     "packages": ["typescript", "eslint", "@eslint/js", "typescript-eslint", "globals",
                                  "eslint-plugin-react-hooks", "@eslint-react/eslint-plugin",
                                  "@eslint-community/eslint-plugin-eslint-comments",
                                  "@vitest/eslint-plugin", "eslint-plugin-jsx-a11y-x",
                                  "eslint-plugin-testing-library"]},
            "tests": {"files": ["vitest.config.ts"], "needs": ["packages"],
                      "packages": ["vitest", "@vitest/coverage-v8", "vite", "@vitejs/plugin-react", "jsdom",
                                   "@testing-library/react", "@testing-library/dom",
                                   "@testing-library/user-event", "msw"]},
            "floor": {"rules": "floor/rules/", "installTools": ["@ast-grep/cli"], "needs": []},
            "packages": {"needs": []}, "skill": {"needs": []}},
    "python": {"types": {"packages": ["ty"], "needs": ["packages"]},
               "lint": {"packages": ["ruff", "ast-grep-cli"], "needs": ["packages"]},
               "tests": {"files": ["tests/conftest.py"], "packages": ["pytest", "pytest-cov", "pytest-socket",
                                                                    "anyio"], "needs": ["packages"]},
               "floor": {"rules": "floor/rules/", "installTools": ["ast-grep-cli"], "needs": []},
               "packages": {"files": ["pyproject.toml"], "needs": []}, "skill": {"needs": []}},
}


# --------------------------------------------------------------------------
# small helpers


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _join(items: list[str]) -> str:
    items = [i for i in dict.fromkeys(items) if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def part_label(root: str) -> str:
    return "./" if root in (".", "") else root.rstrip("/") + "/"


def spec_name(spec: str) -> str:
    """Package name from an npm (`@scope/x@^1`) or Python (`x>=1`) spec."""
    s = str(spec).strip()
    if s.startswith("@"):
        return "@" + s[1:].partition("@")[0]
    return re.split(r"[@<>=!~\[; ]", s, maxsplit=1)[0]


def tool_of(command: str) -> tuple[str, str, bool]:
    """(option key, label, via_shortcut) for a command the project runs."""
    cmd = (command or "").strip()
    m = SCRIPT_RUNNER.match(cmd)
    if m:
        runner = m.group(1) or m.group(3)
        target = m.group(2) or m.group(4)
        key = ("script-" if m.group(1) else f"{runner}-") + re.sub(r"[^\w\-]", "-", target)
        label = f"{runner} run {target}" if m.group(1) else f"{runner} {target}"
        return key, label, True
    for pattern, key, label in TOOLS:
        if re.search(pattern, cmd):
            return key, label, False
    word = (cmd.split() or ["command"])[0]
    return re.sub(r"[^\w\-]", "-", word.rsplit("/", 1)[-1]) or "command", word, False


def load_manifest(stack: str | None) -> dict | None:
    if not stack:
        return None
    path = STACKS / stack / "stack.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _manifest(facts: dict) -> dict | None:
    if facts.get("stackManifest") is not None:
        return facts["stackManifest"]
    return load_manifest(facts.get("cookStack"))


def _pieces_map(facts: dict) -> dict:
    m = _manifest(facts) or {}
    return m.get("pieces") or DEFAULT_PIECES.get(facts.get("cookStack") or "", {})


def piece_deps(manifest: dict | None, floor_pieces: list[str] | None = None) -> dict[str, list[str]]:
    """piece -> pieces it needs. Any ONE listed piece being on is enough; a
    piece is dropped only when every piece it needs is off. `floor.*` expands
    to the floor rule pieces given (or stays a wildcard)."""
    pieces = (manifest or {}).get("pieces") or {}
    floor = list(floor_pieces) if floor_pieces is not None else ["floor.*"]
    deps: dict[str, list[str]] = {}
    for name, spec in pieces.items():
        needs = [n for n in (spec or {}).get("needs") or [] if n]
        if not needs:
            continue
        targets = floor if name == "floor" else [name]
        for t in targets:
            deps[t] = list(needs)
    generic = {"hook.post": ["lint", "floor.*"], "hook.stop": ["types", "lint", "format", "floor.*"],
               "packages.swap": ["lint"], "guard.configs": ["hook.pre"]}
    for piece, needs in generic.items():
        out: list[str] = []
        for n in needs:
            out += floor if n == "floor.*" else [n]
        deps[piece] = out
    return deps


# --------------------------------------------------------------------------
# context: what one part offers


class _Ctx:
    """Everything build_rows needs about one part, derived once from facts."""

    def __init__(self, facts: dict):
        self.facts = facts
        self.root = facts.get("root", ".")
        self.kind = facts.get("kind") or "unknown"
        rn = self.kind == "react-native"
        self.stack = None if rn else facts.get("cookStack")
        self.manifest = _manifest(facts) if self.stack else None
        self.pieces = (self.manifest or {}).get("pieces") or DEFAULT_PIECES.get(self.stack or "", {})
        self.plan = facts.get("cookPlan") or {}
        self.custom = facts.get("custom") or {}
        if self.custom.get("skipped"):
            self.custom = {"dropped": self.custom.get("dropped") or [], "reason": self.custom.get("reason")}
        self.harness = facts.get("harness") or {}
        self.floor = self._floor_pieces()
        self.kits = [k for k in facts.get("kits") or [] if isinstance(k, dict) and k.get("kit")]

    def _floor_pieces(self) -> list[str]:
        if not self.stack:
            return []
        stems = set()
        for op in self.plan.get("ops") or []:
            p = op.get("path", "")
            if op.get("kind") == "floor" and "/rules/" in p and p.endswith((".yml", ".yaml")):
                stems.add(Path(p).stem)
        if not stems and not self.plan:
            spec = self.pieces.get("floor") or {}
            rules = STACKS / self.stack / ((self.manifest or {}).get("floor") or {}).get(
                "rules", spec.get("rules", "floor/rules/"))
            if rules.is_dir():
                stems = {p.stem for p in rules.glob("*.yml")}
        if not stems and self.facts.get("floorEvidence"):
            stems = {k.split(".", 1)[1] for k in self.facts["floorEvidence"] if k.startswith("floor.")}
        return [f"floor.{s}" for s in sorted(stems)]

    # --- options -----------------------------------------------------------

    def cook_option(self, piece: str) -> dict | None:
        if not self.stack:
            return None
        opt = CATALOGUE["stacks"].get(self.stack, {}).get(piece)
        if not opt:
            return None
        if self.stack == "kotlin" and self.plan:   # only the checks this project's build has
            cmds = self.plan.get("commands") or {}
            if not (cmds.get(SLOT[piece]) or (piece == "lint" and cmds.get("lintFile"))):
                return None
            if piece == "lint":
                names = kotlin_checks(cmds)
                return dict(opt, label=names, tool=names, long=names)
        long = (self.pieces.get(piece) or {}).get("label")
        return dict(opt, long=long or opt["label"])

    def yours_options(self, piece: str) -> list[dict]:
        slot = SLOT.get(piece)
        if not slot:
            return []
        cmds = self.custom.get("commands") or {}
        cands = list((self.custom.get("candidates") or {}).get(slot) or [])
        if self.stack == "kotlin":   # the plan already runs every Gradle check the build has
            cands = [c for c in cands if not RX_GRADLE.match(c)]
            cmds = {k: v for k, v in cmds.items() if not RX_GRADLE.match(v)}
        if self.stack == "rust":   # cook's own guesses, narrower than the stack's commands; not the user's choice
            cands = [c for c in cands if c not in RUST_GUESSES]
            cmds = {k: v for k, v in cmds.items() if v not in RUST_GUESSES and k != "lintFile"}
        if cmds.get(slot) and cmds[slot] not in cands:
            cands.insert(0, cmds[slot])
        out, seen = [], set()
        for cmd in cands:
            key, label, short = tool_of(cmd)
            oid = f"yours:{key}"
            n = 2
            while oid in seen:
                oid, n = f"yours:{key}-{n}", n + 1
            seen.add(oid)
            src = (self.custom.get("sources") or {}).get(slot)
            opt = {"id": oid, "label": f"{label} ({src})" if src else label, "kind": "yours",
                   "command": cmd, "shortcut": short}
            if piece == "lint" and cmds.get("lintFile"):
                opt["file"] = cmds["lintFile"]
            out.append(opt)
        if piece == "format" and not out:
            fm = self.harness.get("formatter") or {}
            if fm.get("tool"):
                key = FORMATTER_KEYS.get(fm["tool"], re.sub(r"[^\w\-]", "-", fm["tool"]))
                src = fm.get("source")
                out.append({"id": f"yours:{key}", "label": f"{fm['tool']} ({src})" if src else fm["tool"],
                            "kind": "yours", "command": None, "shortcut": False})
        if piece == "lint" and not out and self.plan.get("lintSkipped"):
            confs = self.plan.get("protectProjectLintConfig") or []
            out.append({"id": "yours:own", "label": f"your linter ({confs[0]})" if confs else "your linter",
                        "kind": "yours", "command": None, "shortcut": False})
        return out

    def optional(self, piece: str) -> dict | None:
        """An offered-but-off candidate (M1: `xcodebuild build`)."""
        slot = SLOT.get(piece)
        for o in (self.custom.get("optional") or self.custom.get("offered") or []):
            if isinstance(o, dict) and o.get("slot") == slot and o.get("command"):
                key, label, _ = tool_of(o["command"])
                return {"id": f"yours:{key}", "label": label, "kind": "yours", "command": o["command"],
                        "why": o.get("reason") or o.get("why") or "offered, off by default"}
        return None

    def dropped_reason(self, piece: str) -> str | None:
        slot = SLOT.get(piece)
        for d in self.custom.get("dropped") or []:
            if d.get("slot") in (slot, f"{slot}File"):
                return f"`{d.get('command', '')}`: {d.get('reason', 'did not work here')}"
        return None

    def user_hooks(self, piece: str, same_job: bool = False) -> list[dict]:
        event = HOOK_EVENT.get(piece)
        jobs = SAME_JOB.get(piece)
        out = []
        for h in self.harness.get("claudeHooks") or []:
            if h.get("event") != event:
                continue
            if same_job and (not jobs or h.get("job") not in jobs):
                continue
            if piece == "guard.configs" and h.get("job") != "guard":
                continue
            out.append(h)
        return out

    def lint_configs(self) -> list[str]:
        return list(self.plan.get("protectProjectLintConfig") or self.custom.get("protectedFiles") or [])

    def ops_for(self, piece: str) -> list[dict]:
        return [op for op in self.plan.get("ops") or [] if op.get("piece") == piece]

    def package_piece(self, spec: str) -> str | None:
        name = spec_name(spec)
        for piece, info in self.pieces.items():
            for p in (info or {}).get("packages") or []:
                if spec_name(p) == name:
                    return piece
            for t in (info or {}).get("installTools") or []:
                if spec_name(t) == name:
                    return "floor" if piece == "floor" else piece
        return None

    def starts(self) -> list[str]:
        out = []
        if self.stack in PREBUILT:
            out.append(self.stack)
        out.append("custom")
        if self.stack:
            out.append("hybrid")
        out.append("blank")
        return out

    def uses_cook(self, start: str) -> bool:
        return bool(self.stack) and start in (self.stack, "hybrid", "blank")

    def kit_piece(self, kit: dict) -> str:
        return "release" if kit.get("piece") == "release" else f"kit.{kit['kit']}"


# --------------------------------------------------------------------------
# recommendation


def _own_tools(ctx: _Ctx) -> list[str]:
    """The user's tools, first per piece; `ruff format` folds into `Ruff`."""
    tools: list[str] = []
    for piece in CORE:
        for o in ctx.yours_options(piece)[:1]:
            name = o["label"].split(" (")[0]
            if not any(name.lower().startswith(t.lower() + " ") or name.lower() == t.lower() for t in tools):
                tools.append(name)
    return tools


# Commands a Go part gets from go.mod alone (cook_detect's toolchain defaults). They
# are not a setup the user chose, so they do not make a part "hybrid" (v1.11.0).
RX_GRADLE = re.compile(r"(?:\./gradlew|gradle)\s")
GRADLE_CHECKS = (("lint", "Android Lint"), ("ktlintCheck", "ktlint"), ("ktfmtCheck", "ktfmt"),
                 ("spotlessCheck", "Spotless"), ("detektMain", "detekt"),
                 ("detektJvmMain", "detekt"), ("detektMainJvm", "detekt"))


def kotlin_checks(cmds: dict) -> str:
    words = str(cmds.get("lint") or "").split()
    names = [label for task, label in GRADLE_CHECKS if task in words]
    if cmds.get("lintFile") and "ktlint" not in names:
        names.append("ktlint")
    return " + ".join(names)


RUST_GUESSES = ("cargo check", "cargo clippy -- -D warnings", "cargo fmt --check", "cargo test")
TOOLCHAIN_DEFAULTS = {"go": {"go-build", "go-vet", "gofmt"},
                      "rust": {"cargo-check", "clippy", "rustfmt", "cargo-fmt", "cargo-test"}}


def _chosen_tools(ctx: _Ctx, piece: str) -> list[dict]:
    skip = TOOLCHAIN_DEFAULTS.get(ctx.stack or "", set())
    return [o for o in ctx.yours_options(piece)
            if re.sub(r"-\d+$", "", o["id"].split(":", 1)[1]) not in skip]


def _auto_start(ctx: _Ctx) -> str:
    if not ctx.stack:
        return "custom"
    own = bool(_chosen_tools(ctx, "types") or _chosen_tools(ctx, "lint"))
    prefs = [p for p in ctx.facts.get("prefs") or [] if p.get("piece") in CORE]
    if any(p.get("want") == "keep" or _pref_matches_yours(ctx, p) for p in prefs):
        own = True
    elif prefs and all(p.get("want") == "cook" for p in prefs):
        own = False
    return "hybrid" if own else ctx.stack


def _pref_matches_yours(ctx: _Ctx, pref: dict) -> bool:
    want = str(pref.get("want") or "").lower()
    if want in ("off", "keep", "cook", ""):
        return False
    return any(want in (o["id"].split(":", 1)[1], o["label"].lower().split(" (")[0])
               for o in ctx.yours_options(pref.get("piece", "")))


def recommend(facts: dict) -> dict:
    """{"start": web|python|custom|hybrid, "reason": one sentence, "short": header form}."""
    ctx = _Ctx(facts)
    start = _auto_start(ctx)
    kind = CATALOGUE["kinds"].get(ctx.kind, CATALOGUE["kinds"]["unknown"])
    rows = _base_rows(ctx, start)
    on = {r["piece"]: r for r in rows}
    if start == "custom":
        tools = _own_tools(ctx)
        why = kind.get("noCook") or "no cook stack matches this part"
        if ctx.kind == "react-native":
            reason = "React Native: cook builds from your own scripts; the web stack doesn't fit."
            short = "your own scripts" + (f" ({_join(tools)})" if tools else "")
        elif tools:
            reason = f"No pre-built cook stack for {kind['label']} ({why}); cook runs what you have: {_join(tools)}."
            short = f"run your {_join(tools)}"
        else:
            reason = f"No pre-built cook stack for {kind['label']} and no checks found; nothing to run yet."
            short = "no checks found"
        return {"start": start, "reason": reason, "short": short}
    added = []
    for piece, word in (("types", "type check"), ("lint", "cook's lint rules"), ("tests", "test setup")):
        r = on.get(piece)
        if r and r["choice"] == "ADD" and str(r["option"]).startswith("cook:"):
            added.append(word)
    if any(p.startswith("floor.") and r["choice"] == "ADD" for p, r in on.items()):
        added.append("security floor")
    if start == "hybrid":
        own = _own_tools(ctx)
        reason = f"You already run {_join(own)}. Recommended: keep yours, add {_join(added) or 'the hooks'}."
        short = f"keep your {' + '.join(dict.fromkeys(own))}, add {_join(added) or 'the hooks'}"
        return {"start": start, "reason": reason, "short": short}
    reason = f"Matches cook's pre-built {start} stack and nothing checks it yet."
    return {"start": start, "reason": reason, "short": f"add {_join(added) or 'cook stack'}"}


# --------------------------------------------------------------------------
# rows


def _row(ctx: _Ctx, piece: str, choice: str, option: str | None, *, label: str | None = None,
         yours: str | None = None, why: str = "", note: str | None = None,
         skip: str | None = None, by: str | None = None) -> dict:
    iss = (ctx.facts.get("issues") or {}).get(piece) or {}
    return {"part": ctx.root, "piece": piece, "recommend": option if choice != "SKIP" else None,
            "recommendLabel": label, "yours": yours, "choice": choice, "option": option,
            "why": why, "issues": iss.get("total") if isinstance(iss, dict) and iss else None,
            "issuesByRule": dict(iss.get("byRule") or {}) if isinstance(iss, dict) else {},
            "needs": [], "droppedBy": None, "note": note, "skipReason": skip, "by": by}


def _ops_why(ctx: _Ctx, piece: str) -> tuple[str, str | None]:
    """Why text for a cook piece from its tagged plan ops; and the yours label
    when cook layers into the user's own config."""
    ops = ctx.ops_for(piece)
    layered = [op["path"] for op in ops if op.get("kind") == "layer"]
    created = [op["path"] for op in ops if op.get("kind") == "create"]
    if layered and ctx.stack == "rust":
        return f"adds cook's lints to {_join(layered) if len(layered) < 4 else _plural(len(layered), 'Cargo.toml file')}", None
    if layered:
        return f"adds cook's settings under yours in {_join(layered)} (yours win)", layered[0]
    if created:
        return f"creates {_join(created)}", None
    return "", None


def _core_row(ctx: _Ctx, piece: str, start: str) -> dict | None:
    cook = ctx.cook_option(piece) if ctx.uses_cook(start) else None
    yours = ctx.yours_options(piece)
    first = yours[0] if yours else None
    yl = first["label"] if first else None
    note = D7_NOTE if first and first.get("shortcut") else None
    if start == "blank":
        if not (cook or yours):
            return None if piece == "format" else _row(ctx, piece, "SKIP", None, skip=_skip_reason(ctx, piece))
        opt = cook or first
        return _row(ctx, piece, "OFF", "off", label=cook["label"] if cook else None, yours=yl,
                    why="custom setup starts blank; not picked", by="blank")
    if cook:
        why, layer_path = _ops_why(ctx, piece)
        if layer_path and not yl:
            yl = f"{cook['tool']} ({layer_path})"
        if piece == "lint" and ctx.plan.get("lintSkipped") and first:
            return _row(ctx, piece, "KEEP", first["id"], label=cook["label"], yours=yl,
                        why="your linter stays; cook adds no second one", note=note)
        if first and start == "hybrid" and first["id"].split(":", 1)[1] != cook["id"].split(":", 1)[1] \
                and not layer_path:
            return _row(ctx, piece, "KEEP", first["id"], label=cook["label"], yours=yl,
                        why=f"yours stays; cook's {cook['tool']} not added", note=note)
        pk = [s for s in ctx.plan.get("packages") or [] if ctx.package_piece(s) == piece]
        if not why and pk:
            why = f"installs {_plural(len(pk), 'package')}"
        if not why and ctx.plan and first:
            return _row(ctx, piece, "KEEP", first["id"], label=cook["label"], yours=yl,
                        why="already set", note=note)
        if not first and not layer_path:
            desc = {"types": "nothing checks types yet", "lint": "nothing lints this part yet",
                    "tests": "no test runner set up yet"}[piece]
            if ctx.stack == "rust":
                desc = "comes with Rust"
            elif ctx.stack == "kotlin":
                desc = "runs through Gradle" if RX_GRADLE.match(str((ctx.plan.get("commands") or {}).get(SLOT[piece]))) \
                    else "checks each edited file"
            why = f"{desc}; {why}" if why else desc
        return _row(ctx, piece, "ADD", cook["id"], label=cook["label"], yours=yl, why=why or "already set")
    if first:
        proof = (ctx.custom.get("proof") or {}).get(SLOT[piece])
        why = {"passed": "already set; passed the check run",
               "findings": "already set; ran and found problems",
               "not-run": "already set (tests never run in hooks)"}.get(proof, "already set")
        if piece == "format":
            why = "already set; checked at end of turn, never fixed"
        return _row(ctx, piece, "KEEP", first["id"], label=EMPTY, yours=yl, why=why, note=note)
    opt = ctx.optional(piece)
    if opt:
        return _row(ctx, piece, "OFF", "off", label=EMPTY, yours=opt["label"], why=opt["why"], by="default")
    if piece == "format":
        return None
    return _row(ctx, piece, "SKIP", None, label=EMPTY, skip=_skip_reason(ctx, piece))


def _skip_reason(ctx: _Ctx, piece: str) -> str:
    dropped = ctx.dropped_reason(piece)
    if dropped:
        return dropped
    kind = CATALOGUE["kinds"].get(ctx.kind) or {}
    if (kind.get("unavailable") or {}).get(piece):
        return kind["unavailable"][piece]
    return {"types": "no type checker found", "lint": "no linter found",
            "tests": "no test command found", "format": "no formatter found"}[piece] + \
        "; add one with Other in custom setup"


def _floor_row(ctx: _Ctx, piece: str) -> dict:
    stem = piece.split(".", 1)[1]
    ev = ctx.facts.get("floorEvidence") or {}
    found = ev.get(piece) or []
    cand = (ctx.facts.get("floorCandidates") or {}).get(piece)
    if cand:   # v1.11.0: a rule built from the code; its evidence is why it is here
        uses, hits = cand.get("uses") or [], cand.get("hits") or found
        if hits:
            why = f"built from your code: {hits[0]} matches" + (f" (+{len(hits) - 1} more)" if len(hits) > 1 else "")
        elif uses:
            why = f"built from your code: {uses[0]} uses this risk area; no match yet"
        else:
            why = "built from your code at an earlier setup; kept"
        return _row(ctx, piece, "ADD", "on", label=FLOOR_LABELS.get(stem, stem.replace("-", " ")), why=why)
    if found:
        why = f"{found[0]} matches this rule" + (f" (+{len(found) - 1} more)" if len(found) > 1 else "")
    elif ev.get("_unavailable"):
        why = "security floor; evidence shown after ast-grep is installed"
    else:
        why = "security floor; no match found"
    return _row(ctx, piece, "ADD", "on", label=FLOOR_LABELS.get(stem, stem.replace("-", " ")),
                why=why)


def _hook_yours(ctx: _Ctx, piece: str, same_job: bool = False) -> str | None:
    hooks = ctx.user_hooks(piece, same_job)
    if not hooks:
        return None
    cmd = str(hooks[0].get("command") or hooks[0].get("job") or "").strip()
    word = tool_of(cmd)[1] if cmd else hooks[0].get("job", "hook")
    return f"your {HOOK_EVENT[piece]}: {word}" + (f" (+{len(hooks) - 1})" if len(hooks) > 1 else "")


def _base_rows(ctx: _Ctx, start: str) -> list[dict]:
    """Recommendation for `start`, before prefs, lock, choices and deps."""
    rows: list[dict] = []
    for piece in CORE:
        r = _core_row(ctx, piece, start)
        if r:
            rows.append(r)
    cook = ctx.uses_cook(start)
    blank = start == "blank"
    if cook:
        rows += [_floor_row(ctx, p) for p in ctx.floor]
    lab = CATALOGUE["pieces"]
    for piece in AFTER_FLOOR:
        if piece in COOK_ONLY and not cook:
            continue
        if piece == "packages":
            specs = ctx.plan.get("packages") or []
            if ctx.stack == "rust" and _ops_why(ctx, piece)[0]:
                rows.append(_row(ctx, piece, "ADD", "on", label=(ctx.pieces.get(piece) or {}).get("label") or lab[piece],
                                 why=_ops_why(ctx, piece)[0]))
            elif ctx.plan and not specs:
                rows.append(_row(ctx, piece, "KEEP", "on", label=lab[piece], why="nothing to install"))
            else:
                n = len(specs)
                why = f"installs {_plural(n, 'dev package')}" if n else "installs cook's dev packages"
                rows.append(_row(ctx, piece, "ADD", "on", label=f"{n} dev packages" if n else lab[piece], why=why))
        elif piece == "packages.swap":
            swaps = ctx.plan.get("swaps") or []
            if swaps:
                rows.append(_row(ctx, piece, "ASK", "on", label=lab[piece], yours=_swap_yours(swaps[0]),
                                 why="swaps your typescript package so ESLint works; ask first"))
        elif piece == "gitignore":
            ops = [op for op in ctx.plan.get("ops") or [] if op.get("kind") == "append"
                   and op.get("path", "").endswith(".gitignore")]
            lines = sum(len(op.get("lines") or []) for op in ops)
            if ctx.plan and not lines:
                rows.append(_row(ctx, piece, "KEEP", "on", label=lab[piece], yours=".gitignore",
                                 why="nothing missing"))
            else:
                rows.append(_row(ctx, piece, "ADD", "on", label=_plural(lines, "line") if lines else lab[piece],
                                 why="adds missing ignore lines"))
        elif piece == "skill":
            files = (ctx.pieces.get("skill") or {}).get("files") or []
            rows.append(_row(ctx, piece, "ADD", "on", label=lab[piece],
                             why=f"adds {files[0]}" if files else "adds the stack's SKILL.md"))
        elif piece == "release":
            continue  # filled by a release kit below
        elif piece == "guard.configs":
            confs = ctx.lint_configs()
            if not confs:
                continue
            theirs = _hook_yours(ctx, piece, True)
            if theirs:
                rows.append(_row(ctx, piece, "ASK", "on", label=lab[piece], yours=theirs,
                                 why=f"your hook already guards; cook would also block edits to {_join(confs[:2])}"))
            else:
                rows.append(_row(ctx, piece, "ADD", "on", label=lab[piece], yours=_join(confs[:2]),
                                 why="the agent may not loosen your lint configs"))
        else:   # hook.pre, hook.post, hook.stop
            same = _hook_yours(ctx, piece, True) if piece in SAME_JOB else None
            if same:
                job = {"hook.post": "you already check on edit", "hook.stop": "you already check at end of turn"}
                rows.append(_row(ctx, piece, "ASK", "on", label=lab[piece], yours=same, why=job[piece]))
            else:
                why = {"hook.pre": "blocks edits to cook's files and configs",
                       "hook.post": "checks each edited file", "hook.stop": "whole-part check at end of turn"}
                rows.append(_row(ctx, piece, "ADD", "on", label=lab[piece], yours=_hook_yours(ctx, piece),
                                 why=why[piece]))
    for kit in ctx.kits:
        d = str(kit.get("default") or "ADD").upper()
        if d == "REPORT":
            continue
        piece = ctx.kit_piece(kit)
        files = [f.get("to") for f in kit.get("files") or [] if f.get("to")]
        yours = f"your {files[0]}" if d == "KEEP" and files else None
        choice = d if d in CHOICES else "ADD"
        opt = "off" if choice == "OFF" else f"kit:{kit['kit']}"
        rows.append(_row(ctx, piece, choice, opt, label=kit["kit"], yours=yours,
                         why=kit.get("why") or "", by="default" if choice == "OFF" else None))
    if blank:
        for r in rows:
            if r["choice"] in ("ADD", "KEEP", "ASK") and not r["piece"].startswith("floor."):
                r.update(choice="OFF", option="off", why="custom setup starts blank; not picked", by="blank")
    return rows


def _swap_yours(swap: str) -> str | None:
    m = re.match(r"typescript: (.*?) ->", swap or "")
    return f"typescript {m.group(1)}" if m else None


def _pieces_allowed(ctx: _Ctx, start: str) -> list[str]:
    """Every piece this part can have, in table order."""
    cook = ctx.uses_cook(start)
    out = list(CORE) + (ctx.floor if cook else [])
    kits = [ctx.kit_piece(k) for k in ctx.kits if str(k.get("default")).upper() != "REPORT"]
    for piece in AFTER_FLOOR:
        if piece in COOK_ONLY and not cook:
            continue
        if piece == "packages.swap" and not ctx.plan.get("swaps"):
            continue
        if piece == "guard.configs" and not ctx.lint_configs():
            continue
        if piece == "release" and "release" not in kits:
            continue
        out.append(piece)
    return out + [k for k in kits if k != "release"]


def _options_allowed(ctx: _Ctx, piece: str, start: str) -> list[str]:
    if piece in CORE:
        out = ["on", "off", "keep", "other"]
        cook = ctx.cook_option(piece) if ctx.uses_cook(start) else None
        if cook:
            out.append(cook["id"])
        out += [o["id"] for o in ctx.yours_options(piece)]
        opt = ctx.optional(piece)
        if opt:
            out.append(opt["id"])
        return out
    if piece.startswith("kit.") or piece == "release":
        return ["on", "off", "keep"] + [f"kit:{k['kit']}" for k in ctx.kits if ctx.kit_piece(k) == piece]
    return ["on", "off", "keep"] if piece in ASK_FIRST else ["on", "off"]


def _part_choice(choices: dict | None, root: str):
    if not isinstance(choices, dict):
        return None
    return (choices.get("parts") or {}).get(root)


def _rest(choices: dict | None, pc) -> str:
    if isinstance(pc, dict) and pc.get("rest") in ("recommended", "blank"):
        return pc["rest"]
    if isinstance(choices, dict) and choices.get("mode") == "custom":
        return "blank"
    return "recommended"


def _pref_text(p: dict) -> str:
    src, text = p.get("source"), p.get("text")
    if src and text:
        return f'{src} "{text}"'
    return src or (f'"{text}"' if text else "your stated preference")


def _set(row: dict, ctx: _Ctx, value: str, why: str, by: str, other: dict | None = None) -> None:
    """Apply one explicit value (choices / flags / pref) to a row."""
    piece = row["piece"]
    yours = ctx.yours_options(piece) if piece in CORE else []
    if value == "off":
        row.update(choice="OFF", option="off", why=why, by=by)
        return
    if value == "keep":
        if yours:
            row.update(choice="KEEP", option=yours[0]["id"], why=why, by=by,
                       note=D7_NOTE if yours[0].get("shortcut") else None)
        elif row["choice"] == "ASK" or piece.startswith("kit.") or piece == "release":
            row.update(choice="KEEP", why=f"{why}: yours stays, cook's not applied", by=by)
        else:
            row["why"] = f"{row['why']}; {why} (nothing of yours to keep)".lstrip("; ")
        return
    if value == "other":
        cmd = (other or {}).get("command", "")
        row.update(choice="ADD", option="other", yours=f"other: {cmd}"[:60], why=why, by=by, note=D7_NOTE,
                   other={k: v for k, v in (other or {}).items() if k in ("command", "file")})
        return
    if value == "on":
        if row["choice"] in ("ASK", "OFF", "SKIP") or row["option"] in (None, "off"):
            cook = ctx.cook_option(piece)
            opt = cook["id"] if cook and piece in CORE else (row["recommend"] or "on")
            if piece.startswith("kit.") or piece == "release":
                opt = next((f"kit:{k['kit']}" for k in ctx.kits if ctx.kit_piece(k) == piece), "on")
            if piece in CORE and not cook and yours:
                row.update(choice="KEEP", option=yours[0]["id"], why=why, by=by)
                return
            if piece in CORE and not cook:
                return
            row.update(choice="ADD", option=opt, why=why, by=by)
        else:
            row.update(why=why, by=by)
        return
    if value.startswith("cook:") or value.startswith("kit:"):
        row.update(choice="ADD", option=value, why=why, by=by, note=None)
        return
    if value.startswith("yours:"):
        opt = next((o for o in yours if o["id"] == value), None) or ctx.optional(piece)
        row.update(choice="KEEP", option=value, why=why, by=by,
                   yours=(opt or {}).get("label", row["yours"]),
                   note=D7_NOTE if opt and opt.get("shortcut") else None)
        return
    # a tool name from a pref: match theirs, then cook's
    want = value.lower()
    for o in yours:
        if want in (o["id"].split(":", 1)[1], o["label"].lower().split(" (")[0]):
            _set(row, ctx, o["id"], why, by)
            return
    cook = ctx.cook_option(piece)
    if cook and want in (cook["id"].split(":", 1)[1], cook["tool"].lower()):
        _set(row, ctx, cook["id"], why, by)
        return
    row["why"] = f"{row['why']}; {why} (cook can't install that tool)".lstrip("; ")


def _drop_deps(ctx: _Ctx, rows: list[dict]) -> None:
    deps = piece_deps({"pieces": ctx.pieces} if ctx.stack else None, ctx.floor)
    by = {r["piece"]: r for r in rows}
    for r in rows:
        r["needs"] = [n for n in deps.get(r["piece"], []) if n in by]
    on = lambda p: p in by and by[p]["choice"] in ("ADD", "KEEP")  # noqa: E731
    changed = True
    while changed:
        changed = False
        for r in rows:
            if r["choice"] not in ("ADD", "KEEP", "ASK"):
                continue
            needs = r["needs"]
            generic = r["piece"] in ("hook.post", "hook.stop", "packages.swap", "guard.configs")
            # stack.json needs bind cook's own options only; generic needs always.
            if not needs or (not generic and not str(r["option"]).startswith("cook:")):
                continue
            if any(on(n) for n in needs):
                continue
            first = next((n for n in needs if n in by), needs[0])
            names = [n for n in needs if not n.startswith("floor.")]
            if any(n.startswith("floor.") for n in needs):
                names.append("floor rules")
            what = " or ".join(names)
            r.update(choice="OFF", option="off", droppedBy=first, by="dependency",
                     why=f"needs {what}, which {'is' if len(names) == 1 else 'are'} off")
            changed = True


def _rows_for(facts: dict, choices: dict | None) -> list[dict]:
    ctx = _Ctx(facts)
    pc = _part_choice(choices, ctx.root)
    if pc == "skip":
        return []
    start = pc.get("start") if isinstance(pc, dict) and pc.get("start") in ctx.starts() else _auto_start(ctx)
    rows = _base_rows(ctx, start)
    by = {r["piece"]: r for r in rows}
    explicit = (pc.get("pieces") or {}) if isinstance(pc, dict) else {}
    others = (pc.get("other") or {}) if isinstance(pc, dict) else {}
    lock = facts.get("lockPart") or {}
    lock_off = set(lock.get("off") or [])
    lock_custom = lock.get("setupMode") == "custom" and isinstance(lock.get("pieces"), dict)
    # pieces the user chose that the recommendation has no row for (e.g. format: other)
    for piece in explicit:
        if piece not in by and piece in _pieces_allowed(ctx, start) and explicit[piece] != "off":
            r = _row(ctx, piece, "OFF", "off", label=EMPTY)
            rows.append(r)
            by[piece] = r
    order = {p: i for i, p in enumerate(_pieces_allowed(ctx, start))}
    rows.sort(key=lambda r: (order.get(r["piece"], len(order)),))
    for r in rows:
        piece = r["piece"]
        if piece in explicit:
            val = explicit[piece]
            if r["choice"] == "SKIP" and val not in ("other", "off"):
                continue
            _set(r, ctx, val, "your pick", "user", others.get(piece))
            continue
        if r["choice"] == "SKIP":
            continue
        if piece in lock_off:
            r.update(choice="OFF", option="off", by="user", why="off by you (kept across updates)")
            continue
        if lock_custom and piece not in lock["pieces"] and choices is None:
            r.update(choice="OFF", option="off", by="custom",
                     why="new piece; offered in the menu (custom parts never add one by themselves)")
            continue
        if pc is not None and _rest(choices, pc) == "blank" and not piece.startswith("floor."):
            if r["choice"] != "OFF":
                r.update(choice="OFF", option="off", by="blank", why="not picked (custom setup starts blank)")
            continue
        for p in facts.get("prefs") or []:
            if p.get("piece") != piece or p.get("part", "*") not in ("*", ctx.root):
                continue
            src = _pref_text(p)
            if piece.startswith("floor.") and p.get("want") == "off":
                r["why"] = (f"{r['why']}; {src}: a preference can't turn off the security floor "
                            f"(name it with --off {ctx.root}:{piece})")
                continue
            _set(r, ctx, str(p.get("want") or ""), src, "pref")
    if isinstance(choices, dict):
        use = set(choices.get("useCook") or [])
        for r in rows:
            if r["choice"] == "ASK" and r["piece"] not in explicit:
                key = r["piece"]
                if key in use or f"{ctx.root}:{key}" in use or (r["option"] or "") in use:
                    r.update(choice="ADD", why="you said use cook's", by="user")
    _auto_packages(ctx, rows, explicit)
    _drop_deps(ctx, rows)
    _mark_diffs(ctx, rows)
    for r in rows:
        opt = str(r["option"] or "")
        if opt.startswith("yours:") and r["piece"] in CORE:
            o = next((o for o in ctx.yours_options(r["piece"]) if o["id"] == opt), None) or ctx.optional(r["piece"])
            if o and o.get("command"):
                r["command"] = {"command": o["command"], **({"file": o["file"]} if o.get("file") else {})}
    return rows


def _auto_packages(ctx: _Ctx, rows: list[dict], explicit: dict) -> None:
    """`packages` is the install step, not a tool: when blank / custom mode
    left it unpicked, it follows the cook pieces the user did pick."""
    by = {r["piece"]: r for r in rows}
    pk = by.get("packages")
    if not pk or "packages" in explicit or pk["choice"] != "OFF" or pk.get("by") not in ("blank", "custom"):
        return
    users = [r["piece"] for r in rows if r["choice"] in ("ADD", "KEEP")
             and "packages" in ((ctx.pieces.get("floor" if r["piece"].startswith("floor.") else r["piece"]) or {})
                                .get("needs") or [])
             and (str(r["option"]).startswith("cook:") or r["piece"].startswith("floor."))]
    if users:
        pk.update(choice="ADD", option="on", by=None, why=f"needed by {_join(users[:3])}")


def _mark_diffs(ctx: _Ctx, rows: list[dict]) -> None:
    counts: dict[str, int] = {}
    for d in ctx.facts.get("differences") or []:
        if d.get("severity") in ASK_SEVERITIES:
            counts[d.get("piece", "")] = counts.get(d.get("piece", ""), 0) + 1
    for r in rows:
        n = counts.get(r["piece"])
        if n and r["choice"] in ("ADD", "KEEP"):
            r["why"] = f"{r['why']}; {_plural(n, 'difference')} ↓".lstrip("; ")


def build_rows(facts: dict, choices: dict | None = None) -> list[dict]:
    """One row per piece for one part, in table order. At most ASK_CAP asks
    (counted with this part's differences); build_all caps per setup."""
    rows = _rows_for(facts, choices)
    _cap([(facts, rows)], choices)
    return rows


# --------------------------------------------------------------------------
# differences and the ask cap


def _diff_items(facts: dict, rows: list[dict], choices: dict | None) -> list[dict]:
    use = set((choices or {}).get("useCook") or []) if isinstance(choices, dict) else set()
    row_no = {r["piece"]: i + 1 for i, r in enumerate(rows)}
    letters: dict[str, int] = {}
    items = []
    for d in facts.get("differences") or []:
        piece = d.get("piece", "")
        n = row_no.get(piece)
        k = letters.get(piece, 0)
        letters[piece] = k + 1
        num = str(n) if n else "x"
        label = f"{num}{chr(ord('a') + k % 26)}"
        key = d.get("diffKey")
        answered = key in use
        pid = part_label(facts.get("root", ".")).rstrip("/") or "."
        items.append({"diffKey": key, "label": label, "id": f"{pid}:{label}",
                      "part": facts.get("root", "."), "piece": piece, "severity": d.get("severity", "style"),
                      "text": d.get("text", ""), "trade": d.get("trade"), "file": d.get("file"),
                      "line": d.get("line"), "useCook": bool(d.get("useCook")),
                      "answer": "use cook's" if answered else "keep yours", "answered": answered,
                      "ask": d.get("severity") in ASK_SEVERITIES, "overCap": False})
    return items


def _cap(parts: list[tuple[dict, list[dict]]], choices: dict | None) -> list[list[dict]]:
    """Rank every ask in the setup; keep the top ASK_CAP. Over-cap differences
    move to the report; over-cap ask-first rows keep the user's side (KEEP)."""
    diffs = [_diff_items(f, rows, choices) for f, rows in parts]
    queue = []
    for pi, (_f, rows) in enumerate(parts):
        for d in diffs[pi]:
            if d["ask"] and not d["answered"]:
                queue.append((SEVERITY_RANK[d["severity"]], pi, len(queue), "diff", d))
        for r in rows:
            if r["choice"] == "ASK":
                queue.append((SEVERITY_RANK["ask-first"], pi, len(queue), "row", r))
    queue.sort(key=lambda q: (q[0], q[1], q[2]))
    for _, _, _, what, item in queue[ASK_CAP:]:
        if what == "diff":
            item["ask"], item["overCap"] = False, True
        else:
            item.update(choice="KEEP", by="cap",
                        why=f"{item['why']}; not asked (over {ASK_CAP} questions): yours stays, "
                            "see status --differences")
    return diffs


def differences_rows(facts: dict, rows: list[dict] | None = None, choices: dict | None = None) -> dict:
    """{"ask": [...asked or answered, labelled 2a...], "report": [...style + over-cap]}."""
    rows = rows if rows is not None else _rows_for(facts, choices)
    items = _cap([(facts, rows)], choices)[0]
    return _split_diffs(items)


def _split_diffs(items: list[dict]) -> dict:
    return {"ask": [d for d in items if d["ask"] or d["answered"]],
            "report": [d for d in items if not (d["ask"] or d["answered"])]}


def build_all(facts_list: list[dict], choices: dict | None = None) -> list[dict]:
    """Every part: {"root", "kind", "recommended", "start", "rows", "differences"},
    with the ask cap applied across the whole setup."""
    parts = [(f, _rows_for(f, choices)) for f in facts_list]
    diffs = _cap(parts, choices)
    out = []
    for (f, rows), items in zip(parts, diffs, strict=True):
        ctx = _Ctx(f)
        pc = _part_choice(choices, ctx.root)
        rec = recommend(f)
        start = "skip" if pc == "skip" else (
            pc.get("start") if isinstance(pc, dict) and pc.get("start") in ctx.starts() else rec["start"])
        out.append({"root": ctx.root, "kind": ctx.kind, "cookStack": ctx.stack, "recommended": rec,
                    "start": start, "rows": rows, "differences": _split_diffs(items),
                    "report": [k.get("reportLine") for k in ctx.kits
                               if str(k.get("default")).upper() == "REPORT" and k.get("reportLine")]})
    return out


# --------------------------------------------------------------------------
# choices: validation, flags, merging


def _load(obj):
    if isinstance(obj, (str, bytes)):
        try:
            return json.loads(obj), None
        except ValueError as e:
            return None, f"bad JSON: {e}"
    return obj, None


def validate_choices(obj, facts_by_part: dict) -> list[str]:
    """Every problem in a choices object (D9). Empty list = valid."""
    obj, err = _load(obj)
    if err:
        return [err]
    if not isinstance(obj, dict):
        return ["choices must be a JSON object"]
    errs = []
    if obj.get("choicesVersion") != 1:
        errs.append(f"choicesVersion must be 1 (got {obj.get('choicesVersion')!r})")
    if obj.get("mode", "recommended") not in ("custom", "recommended"):
        errs.append(f"mode must be custom or recommended (got {obj.get('mode')!r})")
    parts = obj.get("parts", {})
    if not isinstance(parts, dict):
        return errs + ["parts must be an object keyed by part root"]
    known_diffs: dict[str, dict] = {}
    kit_ids = set()
    for f in facts_by_part.values():
        for d in f.get("differences") or []:
            known_diffs[d.get("diffKey")] = d
        kit_ids |= {f"kit:{k.get('kit')}" for k in f.get("kits") or [] if isinstance(k, dict)}
    roots = ", ".join(facts_by_part) or "none"
    for root, pc in parts.items():
        if root not in facts_by_part:
            errs.append(f"unknown part '{root}' (parts: {roots})")
            continue
        if pc == "skip":
            continue
        if not isinstance(pc, dict):
            errs.append(f"{root}: must be \"skip\" or an object")
            continue
        ctx = _Ctx(facts_by_part[root])
        start = pc.get("start")
        if start is not None and start not in ctx.starts():
            errs.append(f"{root}: start '{start}' doesn't fit this part (choose {'|'.join(ctx.starts())})")
            start = None
        start = start or _auto_start(ctx)
        if pc.get("rest", "recommended") not in ("recommended", "blank"):
            errs.append(f"{root}: rest must be recommended or blank (got {pc.get('rest')!r})")
        pieces = pc.get("pieces") or {}
        others = pc.get("other") or {}
        if not isinstance(pieces, dict) or not isinstance(others, dict):
            errs.append(f"{root}: pieces and other must be objects")
            continue
        allowed = _pieces_allowed(ctx, start)
        for piece, val in pieces.items():
            if piece not in allowed:
                hint = ""
                if piece.startswith("floor."):
                    hint = f" (floor pieces: {', '.join(ctx.floor) or 'none'}; give the exact name)"
                errs.append(f"{root}: unknown piece '{piece}'{hint}")
                continue
            opts = _options_allowed(ctx, piece, start)
            if not isinstance(val, str) or val not in opts:
                errs.append(f"{root}: unknown option {val!r} for {piece} (options: {', '.join(opts)})")
                continue
            if val == "other":
                o = others.get(piece)
                if not isinstance(o, dict) or not str(o.get("command") or "").strip():
                    errs.append(f"{root}: {piece} is 'other' but other.{piece}.command is missing")
                elif o.get("file") is not None and "{file}" not in str(o.get("file")):
                    errs.append(f"{root}: other.{piece}.file must contain {{file}}")
        for piece in others:
            if piece not in CORE:
                errs.append(f"{root}: other is only for {', '.join(CORE)} (got '{piece}')")
    use = obj.get("useCook") or []
    if not isinstance(use, list):
        errs.append("useCook must be a list")
        use = []
    for key in use:
        if key in known_diffs:
            d = known_diffs[key]
            if not d.get("useCook"):
                where = f"{d.get('file')}:{d.get('line')}" if d.get("line") else str(d.get("file"))
                errs.append(f"useCook '{key}': cook can't change this one; edit {where} by hand")
        elif key in kit_ids or key in ASK_FIRST or key.split(":")[-1] in ASK_FIRST:
            continue
        else:
            errs.append(f"useCook: unknown difference '{key}'")
    return errs


def apply_choices(facts: dict, choices) -> tuple[list[dict], list[str]]:
    choices, err = _load(choices)
    if err:
        return build_rows(facts), [err]
    errs = validate_choices(choices, {facts.get("root", "."): facts})
    if errs:
        return build_rows(facts), errs
    return build_rows(facts, choices), []


def flags_to_choices(off: list[str] | None, use_cook: list[str] | None, parts: dict,
                     mode: str = "recommended") -> dict:
    """Mode A flags -> the choices structure. `parts`: {root: None | stack |
    custom | skip | hybrid | blank} for every part found (the --part values
    filled in). `--off lint` hits every part; `--off api:lint` one."""
    out: dict = {"choicesVersion": 1, "mode": mode, "parts": {}, "useCook": list(use_cook or [])}
    for root, start in (parts or {}).items():
        if start == "skip":
            out["parts"][root] = "skip"
        elif start:
            out["parts"][root] = {"start": start}
    for item in off or []:
        for word in str(item).split(","):
            word = word.strip()
            if not word:
                continue
            root, sep, piece = word.rpartition(":")
            targets = [root] if sep else [r for r in parts or {} if out["parts"].get(r) != "skip"]
            for r in targets:
                pc = out["parts"].setdefault(r, {})
                if pc == "skip":
                    continue
                pc.setdefault("pieces", {})[piece] = "off"
    for pc in out["parts"].values():
        if isinstance(pc, dict):
            pc.setdefault("rest", "recommended" if mode == "recommended" else "blank")
    return out


def merge_choices(base: dict | None, over: dict | None) -> dict:
    """A choices file (`base`) with flags (`over`) on top; flags win."""
    if not base:
        return over or {"choicesVersion": 1, "mode": "recommended", "parts": {}}
    if not over:
        return base
    out = json.loads(json.dumps(base))
    for root, pc in (over.get("parts") or {}).items():
        if pc == "skip" or not isinstance(out["parts"].get(root), dict):
            out["parts"][root] = pc
            continue
        tgt = out["parts"][root]
        for k, v in pc.items():
            if k in ("pieces", "other"):
                tgt.setdefault(k, {}).update(v)
            elif k != "rest":
                tgt[k] = v
    out["useCook"] = list(dict.fromkeys((out.get("useCook") or []) + (over.get("useCook") or [])))
    return out


# --------------------------------------------------------------------------
# menu (Mode B)


def _shown(opts: list[dict]) -> list[str]:
    """≤4 option ids for the question tool: overflow folds into `other`."""
    head = [o["id"] for o in opts if o["id"] not in ("other", "off")]
    tail = [o["id"] for o in opts if o["id"] in ("other", "off")]
    if len(head) + len(tail) <= 4:
        return head + tail
    rec = [o["id"] for o in opts if o.get("recommended") and o["id"] not in ("other", "off")]
    head = list(dict.fromkeys(rec + head))[:4 - len(tail)]
    return head + tail


def build_menu(facts_list: list[dict], repo: str = "") -> dict:
    parts, rounds = [], []
    if len(facts_list) > 1:
        rounds.append({"title": "Which parts to set up", "part": None, "pieces": ["parts"],
                       "multiSelect": True, "options": [f.get("root", ".") for f in facts_list] + ["none"]})
    all_rows = build_all(facts_list)
    for f, built in zip(facts_list, all_rows, strict=True):
        ctx = _Ctx(f)
        rec = built["recommended"]
        rows = {r["piece"]: r for r in built["rows"]}
        start = rec["start"]
        deps = piece_deps({"pieces": ctx.pieces} if ctx.stack else None, ctx.floor)
        dependents: dict[str, list[str]] = {}
        for p, needs in deps.items():
            for n in needs:
                dependents.setdefault(n, []).append(p)
        starts = []
        for s in ctx.starts():
            label = {"web": "pre-built web", "python": "pre-built python", "go": "pre-built go", "rust": "pre-built rust",
                     "kotlin": "pre-built kotlin",
                     "custom": "build from my own tools", "hybrid": "mine plus cook's missing pieces",
                     "blank": "blank (pick every piece)"}[s]
            starts.append({"id": s, "label": label, "recommended": s == start})
        steps = []
        for piece in CORE:
            r = rows.get(piece)
            opts = []
            cook = ctx.cook_option(piece) if ctx.stack else None
            if cook:
                opts.append({"id": cook["id"], "label": f"{cook['long']} (cook's kit)", "kind": "cook"})
            for o in ctx.yours_options(piece):
                opts.append({"id": o["id"], "label": f"{o['label']} (yours)", "kind": "yours",
                             "command": o.get("command"), **({"file": o["file"]} if o.get("file") else {}),
                             **({"note": D7_NOTE} if o.get("shortcut") else {})})
            opt = ctx.optional(piece)
            if opt:
                opts.append({"id": opt["id"], "label": f"{opt['label']} (yours, off by default)",
                             "kind": "yours", "command": opt["command"]})
            opts += [{"id": "other", "label": "Other (type a command)", "kind": "other", "note": D7_NOTE},
                     {"id": "off", "label": "Off", "kind": "off"}]
            rec_id = r["option"] if r and r["choice"] in ("ADD", "KEEP") else "off"
            for o in opts:
                o["recommended"] = o["id"] == rec_id
                if o["recommended"]:
                    o["why"] = r["why"] if r else "nothing to run"
            unavailable = r["skipReason"] if r and r["choice"] == "SKIP" else None
            steps.append({"step": "pieces", "piece": piece, "options": opts, "shown": _shown(opts),
                          "needs": deps.get(piece, []), "dependents": dependents.get(piece, []),
                          "unavailable": unavailable})
        ev = f.get("floorEvidence") or {}
        for piece in ctx.floor:
            r = rows.get(piece)
            steps.append({"step": "floor", "piece": piece, "label": r["recommendLabel"] if r else piece,
                          "options": [{"id": "on", "recommended": True, "why": r["why"] if r else ""},
                                      {"id": "off", "recommended": False}],
                          "shown": ["on", "off"], "evidence": list(ev.get(piece) or []),
                          "dependents": dependents.get(piece, [])})
        for piece in ("hook.pre", "guard.configs", "hook.post", "hook.stop"):
            r = rows.get(piece)
            if piece == "guard.configs" and not r:
                continue
            rec_on = bool(r) and r["choice"] in ("ADD",)
            steps.append({"step": "hooks", "piece": piece,
                          "options": [{"id": "on", "recommended": rec_on, "why": r["why"] if r else ""},
                                      {"id": "off", "recommended": not rec_on}],
                          "shown": ["on", "off"], "needs": deps.get(piece, []),
                          "dependents": dependents.get(piece, []),
                          "yours": [f"{h.get('event')}: {h.get('command')}" for h in ctx.user_hooks(piece)]})
        for r in built["rows"]:
            p = r["piece"]
            if p in COOK_ONLY or p == "release" or p.startswith("kit."):
                rec_on = r["choice"] in ("ADD", "KEEP")
                first = "on" if p in COOK_ONLY else (r["option"] if r["option"] != "off" else
                                                     next((f"kit:{k['kit']}" for k in ctx.kits
                                                           if ctx.kit_piece(k) == p), "on"))
                steps.append({"step": "extras", "piece": p, "label": r["recommendLabel"],
                              "options": [{"id": first, "recommended": rec_on, "why": r["why"]},
                                          {"id": "off", "recommended": not rec_on}],
                              "shown": [first, "off"], "needs": deps.get(p, []),
                              "dependents": dependents.get(p, [])})
        lock = f.get("lockPart") or {}
        current = None
        if lock.get("pieces") or lock.get("start"):
            current = {"start": lock.get("start"), "setupMode": lock.get("setupMode"),
                       "pieces": {p: (v or {}).get("option") for p, v in (lock.get("pieces") or {}).items()},
                       "off": list(lock.get("off") or [])}
        parts.append({"root": ctx.root, "kind": ctx.kind, "recommended": {"start": start, "reason": rec["reason"]},
                      "starts": starts, "steps": steps, "current": current})
        rounds += _rounds(ctx.root, steps)
    return {"menuVersion": 1, "repo": repo, "parts": parts, "rounds": rounds}


def _rounds(root: str, steps: list[dict]) -> list[dict]:
    name = part_label(root)
    escape = {"label": "Use the recommendation for the rest", "rest": "recommended"}
    out = []

    def chunk(title: str, pieces: list[str]) -> None:
        for i in range(0, len(pieces), 4):
            more = " (more)" if i else ""
            out.append({"title": f"{name} — {title}{more}", "part": root, "pieces": pieces[i:i + 4],
                        "rest": "recommended", "escape": escape})

    core = ["start"] + [s["piece"] for s in steps if s["step"] == "pieces"]
    chunk("starting point and pieces", core)
    chunk("security floor", [s["piece"] for s in steps if s["step"] == "floor"])
    chunk("hooks", [s["piece"] for s in steps if s["step"] == "hooks"])
    chunk("extras and kits", [s["piece"] for s in steps if s["step"] == "extras"])
    return out


# --------------------------------------------------------------------------
# rendering


def _cut(text: str, w: int) -> str:
    return text if len(text) <= w else (text[:max(w - 1, 0)] + "…")


def _wrap(text: str, w: int) -> list[str]:
    return textwrap.wrap(text, max(w, 10), break_long_words=True, break_on_hyphens=False) or [""]


def _why(r: dict) -> str:
    text = r["skipReason"] if r["choice"] == "SKIP" and r["skipReason"] else (r["why"] or "")
    if r.get("note"):
        text = f"{text} [{r['note']}]" if text else f"[{r['note']}]"
    return text


def _header(facts: dict, rows: list[dict], width: int, start: str | None) -> list[str]:
    rec = recommend(facts)
    kind = facts.get("cookStack") if facts.get("kind") != "react-native" and facts.get("cookStack") \
        else facts.get("kind") or "unknown"
    head = f"{part_label(facts.get('root', '.'))}  ({kind})   "
    if start and start not in (rec["start"],):
        tail = f"Start: {start} (your pick). Recommended: {rec['start']} — {rec['short']}"
    else:
        tail = f"Recommended: {rec['start']} — {rec['short']}"
    return textwrap.wrap(head + tail, width, subsequent_indent="   ") or [head]


def render_table(part_rows: list[dict], facts: dict, width: int | None = None,
                 diffs: dict | None = None, start: str | None = None) -> list[str]:
    """The setup table for one part (plan "The table"). Plain text, fixed width."""
    if width is None:
        width = shutil.get_terminal_size((100, 24)).columns
    width = max(int(width), 60)
    if start == "skip" or (not part_rows and facts.get("root") is not None and start == "skip"):
        return [f"{part_label(facts.get('root', '.'))}  skipped (your pick)"]
    out = _header(facts, part_rows, width, start)
    out.append("")
    if not part_rows:
        out.append(" nothing to set up for this part")
        return out
    cols = ["#", "Piece", "cook recommends", "Yours today", "Issues", "Choice", "Why"]
    cells = [[str(i + 1), r["piece"], r["recommendLabel"] or EMPTY, r["yours"] or EMPTY,
              "" if r["issues"] is None else str(r["issues"]), r["choice"], _why(r)]
             for i, r in enumerate(part_rows)]
    w = [max(len(c), *(len(row[i]) for row in cells)) for i, c in enumerate(cols)]
    w[2], w[3] = min(w[2], 24), min(w[3], 24)
    right = {0, 4}

    def total(keep: list[int]) -> int:
        return 1 + sum(w[i] for i in keep if i != 6) + 2 * (len(keep) - 1)

    keep = [0, 1, 2, 3, 4, 5, 6]
    inline = True
    if total(keep) + 24 > width:
        keep.remove(3)                       # 1. drop "Yours today"
    if total(keep) + 24 > width:
        inline = False                       # 2. wrap Why under the row
        no_why = [k for k in keep if k != 6]
        if all(not c[4] for c in cells) and total(no_why) > width:
            keep.remove(4)
            no_why.remove(4)
        over = total(no_why) - width
        if over > 0:
            w[2] = max(8, w[2] - over)
        if total(no_why) > width and 4 in keep:   # still too wide: issues move into Why
            keep.remove(4)
            for c in cells:
                if c[4]:
                    c[6] = f"{c[4]} issues; {c[6]}"
    why_w = width - total(keep) if inline else width - 6

    def line(vals: list[str]) -> str:
        parts = []
        for i in keep:
            if i == 6 and not inline:
                continue
            v = vals[i] if i == 6 else _cut(vals[i], w[i])
            parts.append(v.rjust(w[i]) if i in right else (v if i == 6 else v.ljust(w[i])))
        return (" " + "  ".join(parts)).rstrip()

    head = list(cols)
    head[6] = "Why"
    out.append(line(head))
    for vals in cells:
        why_lines = _wrap(vals[6], why_w) if vals[6] else [""]
        if inline:
            first = list(vals)
            first[6] = why_lines[0]
            out.append(line(first))
            pad = " " * total(keep) if 6 in keep else ""
            out += [(pad + wl).rstrip() for wl in why_lines[1:]]
        else:
            out.append(line(vals))
            if vals[6]:
                out += ["      " + wl for wl in why_lines]
    diffs = diffs if diffs is not None else differences_rows(facts, part_rows)
    asked = diffs.get("ask") or []
    if asked:
        out.append("")
        out += [" " + wl for wl in _wrap("Differences worth your call (cook will not change these "
                                         "unless you say so):", width - 1)]
        for d in asked:
            text = f"{d['piece']}: {d['text']}   [{d['answer']}]"
            for j, wl in enumerate(_wrap(text, width - 6)):
                out.append(f" {d['label']:<4}{wl}" if j == 0 else "      " + wl)
    report = diffs.get("report") or []
    if report:
        over = sum(1 for d in report if d.get("overCap"))
        style = len(report) - over
        bits = []
        if over:
            bits.append(f"{_plural(over, 'more difference')} not asked (question limit)")
        if style:
            bits.append(f"{_plural(style, 'style difference')} listed, never asked")
        out.append("")
        out += [(" " + wl) for wl in _wrap(f"{'; '.join(bits)}: see status --differences.", width - 1)]
    return out


def render_summary(all_rows) -> list[str]:
    """Off pieces per part, the issue summary line, high-count rules as OFF
    candidates (never chosen for the user)."""
    if isinstance(all_rows, dict):
        groups = list(all_rows.items())
    else:
        groups = {}
        for r in all_rows:
            groups.setdefault(r["part"], []).append(r)
        groups = list(groups.items())
    out = []
    for root, rows in groups:
        offs = []
        for r in rows:
            if r["choice"] != "OFF":
                continue
            tag = {"user": "by you", "pref": "your preference", "dependency": f"needs {r['droppedBy']}",
                   "blank": "not picked", "custom": "new, not added", "default": "off by default"}.get(r.get("by"), "")
            sec = "security rule " if r["piece"].startswith("floor.") else ""
            offs.append(f"{sec}{r['piece']}" + (f" ({tag})" if tag else ""))
        if offs:
            out.append(f"Off in {part_label(root)}: {', '.join(offs)}")
    asks = sum(1 for _, rows in groups for r in rows if r["choice"] == "ASK")
    if asks:
        out.append(f"{_plural(asks, 'row')} marked ASK need your answer; unanswered, yours stays.")
    total = 0
    by_rule: dict[tuple[str, str, str], int] = {}
    for root, rows in groups:
        for r in rows:
            if r["choice"] in ("ADD", "KEEP") and r["issues"]:
                total += r["issues"]
                for rule, n in (r.get("issuesByRule") or {}).items():
                    by_rule[(root, r["piece"], rule)] = by_rule.get((root, r["piece"], rule), 0) + n
    if total:
        ranked = sorted(by_rule.items(), key=lambda kv: (-kv[1], kv[0]))
        line = f"cook's rules would flag {total} issues in your existing code"
        top = ranked[:3]
        if top and len(ranked) > len(top):
            line += f": {sum(n for _, n in top)} from {_plural(len(top), 'rule')}"
        elif top:
            line += f": from {_plural(len(top), 'rule')}"
        out.append(line + ".")
        for (root, piece, rule), n in ranked:
            if n >= HIGH_RULE_COUNT or n >= HIGH_RULE_SHARE * total:
                out.append(f"  {rule} ({part_label(root)} {piece}) flags {n}: a candidate to turn off if it "
                           f"doesn't fit your code. Your call; cook won't decide.")
    return out


def rows_json(facts_list: list[dict], choices: dict | None = None) -> dict:
    """The data the tables are drawn from (Q3: the agent copies it exactly)."""
    built = build_all(facts_list, choices)
    rows_by = {b["root"]: b["rows"] for b in built}
    return {"rowsVersion": 1,
            "parts": [{k: b[k] for k in ("root", "kind", "cookStack", "recommended", "start", "rows",
                                         "differences", "report")} for b in built],
            "summary": render_summary(rows_by)}


def render_all(facts_list: list[dict], choices: dict | None = None, width: int | None = None) -> list[str]:
    """Every part's table plus the summary, as setup's dry run prints them."""
    built = build_all(facts_list, choices)
    by_root = {f.get("root", "."): f for f in facts_list}
    out: list[str] = []
    for b in built:
        out += render_table(b["rows"], by_root[b["root"]], width, b["differences"], b["start"])
        out.append("")
    out += render_summary({b["root"]: b["rows"] for b in built})
    return out


def selected(rows: list[dict], diffs: dict | list | None = None) -> dict:
    """What cook_stack needs to filter its plan for one part."""
    on = {r["piece"] for r in rows if r["choice"] in ("ADD", "KEEP")}
    items = diffs.get("ask", []) + diffs.get("report", []) if isinstance(diffs, dict) else list(diffs or [])
    return {"pieces_on": on,
            "off": [r["piece"] for r in rows if r["choice"] == "OFF"],
            "offBy": {r["piece"]: r.get("by") for r in rows if r["choice"] == "OFF"},
            "ask": [r["piece"] for r in rows if r["choice"] == "ASK"],
            "options": {r["piece"]: r["option"] for r in rows if r["choice"] in ("ADD", "KEEP")},
            "other": {r["piece"]: r["other"] for r in rows if r.get("other") and r["piece"] in on},
            "yours": {r["piece"]: r["command"] for r in rows if r.get("command") and r["piece"] in on},
            "use_cook": [d["diffKey"] for d in items if d.get("answered")]}
