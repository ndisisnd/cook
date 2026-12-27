#!/usr/bin/env bash
# cook install script
# Usage: curl -fsSL https://raw.githubusercontent.com/ndisisnd/cook/main/install.sh | bash
# Override destination: COOK_DIR=~/.claude/skills/cook bash install.sh
# Install from a local clone (no network): COOK_SRC=/path/to/cook bash install.sh

set -euo pipefail

TARBALL="https://codeload.github.com/ndisisnd/cook/tar.gz/refs/heads/main"
DEST="${COOK_DIR:-$HOME/.claude/skills/cook}"
# Install from a local clone instead of downloading (no network; instant).
# Usage: COOK_SRC=/path/to/cook bash install.sh
SRC="${COOK_SRC:-}"

RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

FILES=(
  SKILL.md
  kits/apple/verify-release.sh
  kits/dart/analysis_options.yaml
  kits/shell/rules/download-piped-to-shell.yml
  kits/shell/rules/eval-variable.yml
  kits/shell/rules/predictable-tmp-file.yml
  kits/shell/rules/tls-check-off.yml
  refs/payload-reuse.md
  refs/protocol-cook.md
  refs/protocol-explicit.md
  refs/protocol-manual.md
  refs/protocol-setup.md
  refs/telemetry.md
  scripts/check_freshness.py
  scripts/check_index_routes.py
  scripts/check_stacks.py
  scripts/cook_cache.py
  scripts/cook_compile.py
  scripts/cook_detect.py
  scripts/cook_hook.py
  scripts/cook_layer.py
  scripts/cook_pieces.py
  scripts/cook_route.py
  scripts/cook_run.py
  scripts/cook_shell.py
  scripts/cook_stack.py
  scripts/cook_telemetry.py
  scripts/cook_update.py
  scripts/gen_install_files.py
  stacks/SPEC.md
  stacks/go/.golangci.yml
  stacks/go/SKILL.md
  stacks/go/_INDEX.md
  stacks/go/floor/candidates/rules/cors-wildcard-credentials.yml
  stacks/go/floor/candidates/rules/gorm-sql-string-building.yml
  stacks/go/floor/candidates/rules/jwt-parse-unverified.yml
  stacks/go/floor/candidates/rules/template-unescaped-variable.yml
  stacks/go/floor/candidates/when/cors-wildcard-credentials.yml
  stacks/go/floor/candidates/when/gorm-sql-string-building.yml
  stacks/go/floor/candidates/when/jwt-parse-unverified.yml
  stacks/go/floor/candidates/when/template-unescaped-variable.yml
  stacks/go/floor/rules/exec-shell-c.yml
  stacks/go/floor/rules/http-client-needs-timeout.yml
  stacks/go/floor/rules/http-serve-no-timeouts.yml
  stacks/go/floor/rules/http-server-needs-timeouts.yml
  stacks/go/floor/rules/sql-string-building.yml
  stacks/go/floor/rules/tls-insecure-skip-verify.yml
  stacks/go/floor/sgconfig.yml
  stacks/go/refs/http.md
  stacks/go/refs/sql.md
  stacks/go/stack.json
  stacks/kotlin/.editorconfig
  stacks/kotlin/SKILL.md
  stacks/kotlin/floor/candidates/rules/cors-any-credentials.yml
  stacks/kotlin/floor/candidates/rules/webview-js-bridge.yml
  stacks/kotlin/floor/candidates/when/cors-any-credentials.yml
  stacks/kotlin/floor/candidates/when/webview-js-bridge.yml
  stacks/kotlin/floor/rules/command-shell-c.yml
  stacks/kotlin/floor/rules/sql-string-building.yml
  stacks/kotlin/floor/rules/tls-trust-all.yml
  stacks/kotlin/floor/rules/weak-cipher.yml
  stacks/kotlin/floor/sgconfig.yml
  stacks/kotlin/stack.json
  stacks/python/SKILL.md
  stacks/python/_INDEX.md
  stacks/python/ast-grep/rules/anthropic-forced-tool-choice.yml
  stacks/python/ast-grep/rules/commit-after-yield.yml
  stacks/python/ast-grep/rules/cors-wildcard-credentials.yml
  stacks/python/ast-grep/rules/fastapi-debug-true.yml
  stacks/python/ast-grep/rules/fastapi-max-body-size.yml
  stacks/python/ast-grep/rules/jwt-decode-unverified.yml
  stacks/python/ast-grep/rules/no-asyncio-run-in-tests.yml
  stacks/python/ast-grep/rules/no-file-suppression.yml
  stacks/python/ast-grep/rules/script-needs-inline-metadata.yml
  stacks/python/ast-grep/rules/subprocess-needs-timeout.yml
  stacks/python/ast-grep/rules/suppression-needs-reason.yml
  stacks/python/ast-grep/rules/testclient-needs-with.yml
  stacks/python/conftest.py
  stacks/python/floor/rules/cors-wildcard-credentials.yml
  stacks/python/floor/rules/fastapi-debug-true.yml
  stacks/python/floor/rules/fastapi-max-body-size.yml
  stacks/python/floor/rules/jwt-decode-unverified.yml
  stacks/python/floor/rules/subprocess-needs-timeout.yml
  stacks/python/floor/rules/subprocess-shell-true.yml
  stacks/python/floor/rules/unsafe-deserialisation.yml
  stacks/python/floor/sgconfig.yml
  stacks/python/layer/ruff.toml
  stacks/python/pyproject.toml
  stacks/python/refs/ai.md
  stacks/python/refs/api.md
  stacks/python/refs/data.md
  stacks/python/refs/typecheckers.md
  stacks/python/sgconfig.yml
  stacks/python/stack.json
  stacks/rust/SKILL.md
  stacks/rust/cargo-config.toml
  stacks/rust/clippy.toml
  stacks/rust/deny.toml
  stacks/rust/floor/candidates/rules/cors-any-credentials.yml
  stacks/rust/floor/candidates/rules/http-client-needs-timeout.yml
  stacks/rust/floor/candidates/rules/jwt-signature-off.yml
  stacks/rust/floor/candidates/when/cors-any-credentials.yml
  stacks/rust/floor/candidates/when/http-client-needs-timeout.yml
  stacks/rust/floor/candidates/when/jwt-signature-off.yml
  stacks/rust/floor/rules/command-shell-c.yml
  stacks/rust/floor/rules/sql-string-building.yml
  stacks/rust/floor/rules/tls-accept-invalid.yml
  stacks/rust/floor/sgconfig.yml
  stacks/rust/layer/lints.toml
  stacks/rust/stack.json
  stacks/stack.schema.json
  stacks/web/SKILL.md
  stacks/web/eslint.config.js
  stacks/web/floor/rules/dangerous-html-unsanitised.yml
  stacks/web/floor/rules/javascript-url.yml
  stacks/web/floor/rules/no-eval.yml
  stacks/web/floor/rules/no-new-function.yml
  stacks/web/floor/rules/postmessage-wildcard.yml
  stacks/web/floor/rules/secret-in-vite-env.yml
  stacks/web/floor/rules/token-in-web-storage.yml
  stacks/web/floor/sgconfig.yml
  stacks/web/javascript/SKILL.md
  stacks/web/javascript/eslint.config.js
  stacks/web/javascript/playwright.config.js
  stacks/web/javascript/vitest.config.js
  stacks/web/layer/eslint.base.mjs
  stacks/web/layer/tsconfig.base.json
  stacks/web/playwright.config.ts
  stacks/web/stack.json
  stacks/web/tsconfig.json
  stacks/web/vitest.config.ts
  standards/android/SKILL.md
  standards/android/_INDEX.md
  standards/android/refs/build.md
  standards/android/refs/compose.md
  standards/android/refs/platform-and-play.md
  standards/android/refs/security.md
  standards/apple/SKILL.md
  standards/apple/_INDEX.md
  standards/apple/refs/tooling.md
  standards/bash/SKILL.md
  standards/bash/_INDEX.md
  standards/bash/refs/portability.md
  standards/cloudflare/SKILL.md
  standards/cloudflare/_INDEX.md
  standards/css/SKILL.md
  standards/css/_INDEX.md
  standards/css/refs/accessibility.md
  standards/css/refs/architecture.md
  standards/css/refs/layout.md
  standards/css/refs/performance.md
  standards/css/refs/security.md
  standards/css/refs/tailwind.md
  standards/css/refs/theming.md
  standards/css/refs/tooling.md
  standards/dart/SKILL.md
  standards/dart/_INDEX.md
  standards/dart/refs/testing.md
  standards/dart/refs/tooling.md
  standards/database/SKILL.md
  standards/database/_INDEX.md
  standards/database/refs/migrations.md
  standards/database/refs/mysql.md
  standards/database/refs/postgresql.md
  standards/database/refs/sqlite.md
  standards/database/refs/tooling.md
  standards/electron/SKILL.md
  standards/electron/_INDEX.md
  standards/flutter/SKILL.md
  standards/flutter/_INDEX.md
  standards/flutter/refs/architecture.md
  standards/flutter/refs/cicd.md
  standards/flutter/refs/localization.md
  standards/flutter/refs/navigation.md
  standards/flutter/refs/networking.md
  standards/flutter/refs/notifications.md
  standards/flutter/refs/state-management.md
  standards/flutter/refs/testing.md
  standards/global/SKILL.md
  standards/global/_INDEX.md
  standards/global/refs/ai.md
  standards/global/refs/api-design.md
  standards/global/refs/auth.md
  standards/global/refs/cicd.md
  standards/global/refs/crypto.md
  standards/global/refs/error-handling.md
  standards/global/refs/event-tracking.md
  standards/global/refs/feature-flags.md
  standards/global/refs/integrations.md
  standards/global/refs/monitoring.md
  standards/global/refs/security.md
  standards/graphql/SKILL.md
  standards/graphql/_INDEX.md
  standards/graphql/refs/schema-design.md
  standards/graphql/refs/security.md
  standards/graphql/refs/tooling.md
  standards/ios/SKILL.md
  standards/ios/_INDEX.md
  standards/ios/refs/background-and-notifications.md
  standards/ios/refs/distribution.md
  standards/ios/refs/navigation-and-ui.md
  standards/ios/refs/privacy-and-accounts.md
  standards/ios/refs/testing.md
  standards/kotlin/SKILL.md
  standards/kotlin/_INDEX.md
  standards/kotlin/refs/backend.md
  standards/kotlin/refs/coroutines.md
  standards/kotlin/refs/testing.md
  standards/kubernetes/SKILL.md
  standards/kubernetes/_INDEX.md
  standards/kubernetes/refs/helm-kustomize.md
  standards/macos/SKILL.md
  standards/macos/_INDEX.md
  standards/macos/refs/distribution.md
  standards/macos/refs/sandbox-and-tcc.md
  standards/macos/refs/windows-and-scenes.md
  standards/nextjs/SKILL.md
  standards/nextjs/_INDEX.md
  standards/nextjs/refs/app-router.md
  standards/nextjs/refs/pages-router.md
  standards/nextjs/refs/rendering-and-caching.md
  standards/nextjs/refs/security.md
  standards/nextjs/refs/styling-and-optimization.md
  standards/nextjs/refs/testing.md
  standards/nextjs/refs/tooling.md
  standards/nodejs/SKILL.md
  standards/nodejs/_INDEX.md
  standards/nodejs/refs/api.md
  standards/nodejs/refs/runtime-safety.md
  standards/nodejs/refs/tooling.md
  standards/react/SKILL.md
  standards/react/_INDEX.md
  standards/react/refs/component-patterns.md
  standards/react/refs/hooks.md
  standards/react/refs/performance.md
  standards/react/refs/security.md
  standards/react/refs/state-management.md
  standards/react/refs/testing.md
  standards/react/refs/tooling.md
  standards/rust/SKILL.md
  standards/rust/_INDEX.md
  standards/rust/refs/async.md
  standards/rust/refs/library-api.md
  standards/rust/refs/unsafe-ffi.md
  standards/supabase/SKILL.md
  standards/supabase/_INDEX.md
  standards/supabase/refs/edge-functions.md
  standards/supabase/refs/keys-and-clients.md
  standards/supabase/refs/migrations.md
  standards/supabase/refs/rls.md
  standards/supabase/refs/tooling.md
  standards/swift/SKILL.md
  standards/swift/_INDEX.md
  standards/swift/refs/concurrency.md
  standards/swift/refs/interop.md
  standards/swift/refs/testing.md
  standards/swift/refs/tooling.md
  standards/tauri/SKILL.md
  standards/tauri/_INDEX.md
  standards/typescript/SKILL.md
  standards/typescript/_INDEX.md
  standards/typescript/refs/cypress.md
  standards/typescript/refs/security.md
  standards/typescript/refs/testing.md
  standards/typescript/refs/tooling.md
  standards/vue/SKILL.md
  standards/vue/_INDEX.md
  standards/vue/refs/state-and-routing.md
  standards/vue/refs/tooling.md
  vocab/intent-vocabulary.json
  vocab/tag-vocabulary.json
)

# Files an earlier cook installed and this one no longer ships. Removed from an
# existing install, because explicit runs load every ref file they find on disk.
# Generated with FILES by scripts/gen_install_files.py.
RETIRED=(
  agents/openai.yaml
  standards/database/refs/postgresql-anti-patterns.md
  standards/database/refs/postgresql-best-practices.md
  standards/database/refs/postgresql-checklist.md
  standards/database/refs/postgresql-implementation.md
  standards/database/refs/redis-best-practices.md
  standards/database/refs/redis-checklist.md
  standards/database/refs/sql-gotchas.md
  standards/flutter/refs/concurrency.md
  standards/flutter/refs/dependency-injection.md
  standards/flutter/refs/design-system.md
  standards/flutter/refs/error-handling.md
  standards/flutter/refs/security.md
  standards/global/refs/architecture.md
  standards/global/refs/debug.md
  standards/global/refs/performance.md
  standards/graphql/refs/conventions.md
  standards/graphql/refs/performance.md
  standards/graphql/refs/testing.md
  standards/ios/refs/app-lifecycle-and-navigation.md
  standards/ios/refs/privacy-and-permissions.md
  standards/ios/refs/ui-and-accessibility.md
  standards/macos/refs/architecture-and-state.md
  standards/macos/refs/hig-conventions.md
  standards/macos/refs/localization.md
  standards/macos/refs/performance-accessibility.md
  standards/nextjs/refs/architecture.md
  standards/nextjs/refs/data-fetching.md
  standards/nextjs/refs/i18n.md
  standards/nextjs/refs/server-actions.md
  standards/nextjs/refs/server-components.md
  standards/nextjs/refs/state-management.md
  standards/nodejs/refs/async-errors.md
  standards/nodejs/refs/testing.md
  standards/review/SKILL.md
  standards/review/_INDEX.md
  standards/review/refs/report-format.md
  standards/review/refs/review-lenses.md
  standards/supabase/refs/checklist.md
  standards/supabase/refs/database-functions.md
  standards/swift/refs/language-conventions.md
  standards/swift/refs/memory-management.md
  standards/swift/refs/performance.md
)

TMP=""
cleanup() {
  [[ -n "$TMP" ]] && rm -rf "$TMP"
  return 0
}
trap cleanup EXIT

die() {
  echo -e "${RED}$1${RESET}" >&2
  exit 1
}

check_deps() {
  # curl and tar are only needed to download; a local-source install skips both.
  if [[ -z "$SRC" ]]; then
    command -v curl &>/dev/null || die "Error: curl is required but not found."
    command -v tar &>/dev/null || die "Error: tar is required but not found."
  fi
  command -v python3 &>/dev/null || die "Error: python3 is required but not found."
}

# Download the repo as a single tarball and expand it into a temp dir, which then
# becomes $SRC. One request, not one-per-file: fetching the 128 runtime files
# individually from raw.githubusercontent tripped its per-IP rate limit around
# request ~100 and returned 429 for the tail of the install.
fetch_source() {
  TMP="$(mktemp -d "${TMPDIR:-/tmp}/cook-install.XXXXXX")"
  local tgz="$TMP/cook.tar.gz"

  echo -e "Downloading ${CYAN}$TARBALL${RESET}"
  curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 10 "$TARBALL" -o "$tgz" \
    || die "Download failed. Check your connection, or install from a local clone: COOK_SRC=/path/to/cook bash install.sh"

  mkdir -p "$TMP/src"
  # GitHub wraps the tree in a <repo>-<ref>/ directory; strip it.
  tar -xzf "$tgz" -C "$TMP/src" --strip-components=1 \
    || die "Could not expand the archive — the download may be corrupt. Re-run to retry."

  [[ -f "$TMP/src/SKILL.md" ]] || die "Archive is missing SKILL.md — unexpected repository layout."
  SRC="$TMP/src"
}

install_file() {
  local rel="$1"
  local dest="$DEST/$rel"
  mkdir -p "$(dirname "$dest")"
  if cp "$SRC/$rel" "$dest" 2>/dev/null; then
    echo -e "  ${GREEN}✓${RESET} $rel"
    return 0
  fi
  echo -e "${RED}  ✗ Missing in source: $rel${RESET}" >&2
  return 1
}

remove_retired() {
  [[ -e "$DEST/.git" ]] && return 0   # a clone: git decides what it holds
  local count=0
  for f in "${RETIRED[@]}"; do
    if [[ -f "$DEST/$f" ]]; then
      rm -f "$DEST/$f"
      rmdir "$(dirname "$DEST/$f")" 2>/dev/null || true
      count=$((count + 1))
    fi
  done
  [[ $count -gt 0 ]] && echo -e "Removed $count retired file(s) from the earlier install"
  return 0
}

main() {
  check_deps

  echo -e "\n${BOLD}cook installer${RESET}"
  echo -e "Destination: ${CYAN}$DEST${RESET}"
  if [[ -n "$SRC" ]]; then
    echo -e "Source: ${CYAN}$SRC${RESET} (local, no network)"
  fi
  echo ""

  if [[ -d "$DEST" && -f "$DEST/SKILL.md" ]]; then
    echo -e "Updating existing install at ${CYAN}$DEST${RESET}\n"
  fi

  if [[ -z "$SRC" ]]; then
    fetch_source
  fi

  # Track failures as a space-separated list (repo paths never contain spaces).
  # bash 3.2 safe — no empty-array-under-set-u traps.
  local failed=""
  for f in "${FILES[@]}"; do
    install_file "$f" || failed="$failed $f"
  done

  local fail_count=0
  for f in $failed; do fail_count=$((fail_count + 1)); done

  echo ""
  if [[ $fail_count -gt 0 ]]; then
    echo -e "${RED}Install finished with $fail_count missing file(s):${RESET}$failed" >&2
    exit 1
  fi

  remove_retired

  # cache directory (writable by cook_cache.py at runtime)
  mkdir -p "$DEST/.agent-skills"

  # make scripts executable
  chmod +x "$DEST/scripts/cook_cache.py" \
            "$DEST/scripts/cook_compile.py" \
            "$DEST/scripts/cook_telemetry.py" \
            "$DEST/scripts/check_index_routes.py"

  local total="${#FILES[@]}"
  echo -e "${GREEN}${BOLD}Installed $total files to $DEST${RESET}"
  echo ""

  echo ""
  echo -e "${BOLD}Usage${RESET}"
  echo "  Ask your coding agent to run /cook (or 'cook') before any coding task."
  echo "  Cook detects your stack, loads the matching standards, and returns a"
  echo "  compiled rules payload — no manual setup required."
  echo "  To set up a project's lint, type-check and security tools, ask your agent"
  echo "  to 'set up this project with cook' (it shows the plan before changing anything)."
  echo ""
  echo -e "${BOLD}Update${RESET}"
  echo "  Ask your agent to run /cook --update."
  echo ""
  echo -e "${BOLD}Skill path${RESET}"
  echo "  $DEST/SKILL.md"
  echo ""
  echo -e "${CYAN}Dedicated to JC ♥${RESET}"
  echo ""
}

main "$@"
