#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/install.sh"
TMP="$(mktemp -d)"; trap 'rm -rf -- "$TMP"' EXIT
export HOME="$TMP/fake-home";mkdir -p "$HOME"
# Simulate dependency manager effects in a fixture directory, never call a real manager.
TEST_MANAGER=apt; TEST_CODEX=yes
find_python(){ [ -f "$TMP/python" ] && echo /synthetic/python3; }
cca_git_ready(){ [ -f "$TMP/git" ]; }
cca_codex_ready(){ [ "$TEST_CODEX" = yes ]; }
cca_manager(){ echo "$TEST_MANAGER"; }
cca_install_package(){ printf '%s:%s\n' "$1" "$2">>"$TMP/operations"; touch "$TMP/$2"; }
cca_setup_skill(){ printf 'skill:%s\n' "$1">>"$TMP/operations"; }
reset(){ rm -f -- "$TMP/python" "$TMP/git" "$TMP/operations"; }
test_no_change(){ [ ! -e "$TMP/operations" ]; }
reset; cca_bootstrap --plan-only >/dev/null;test_no_change;echo PASS_PLAN_NO_ACTIONS
reset; cca_bootstrap <<<"n" >/dev/null;test_no_change;echo PASS_DECLINE_NO_ACTIONS
reset; cca_bootstrap <<<"y" >/dev/null; diff -u <(printf 'apt:python\napt:git\nskill:/synthetic/python3\n') "$TMP/operations";echo PASS_INSTALL_MISSING_IN_ORDER
reset;touch "$TMP/python" "$TMP/git";cca_bootstrap <<<"y" >/dev/null;diff -u <(printf 'skill:/synthetic/python3\n') "$TMP/operations";echo PASS_NO_REINSTALL
reset;touch "$TMP/git";cca_bootstrap <<<"y" >/dev/null;diff -u <(printf 'apt:python\nskill:/synthetic/python3\n') "$TMP/operations";echo PASS_PYTHON_ONLY
reset;TEST_MANAGER=none;if cca_bootstrap <<<"y" >/dev/null;then exit 1;fi;test_no_change;echo PASS_MISSING_MANAGER
reset;TEST_MANAGER=dnf;TEST_CODEX=no;if cca_bootstrap <<<"y" >/dev/null;then exit 1;fi;test_no_change;echo PASS_MISSING_CODEX
reset;TEST_CODEX=yes;mkdir -p "$HOME/.agents/skills/claude-to-codex-adapter-cca";if cca_bootstrap <<<"y" >/dev/null;then exit 1;fi;test_no_change;rmdir "$HOME/.agents/skills/claude-to-codex-adapter-cca";echo PASS_EXISTING_SKILL_REFUSED
reset;cca_install_package(){ printf 'failed:%s\n' "$2">>"$TMP/operations";return 1; };if cca_bootstrap <<<"y" >/dev/null;then exit 1;fi;diff -u <(printf 'failed:python\n') "$TMP/operations";echo PASS_MANAGER_FAILURE_STOPS
echo POSIX_BOOTSTRAP_FIXTURE_9_PASS
