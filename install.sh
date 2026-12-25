#!/usr/bin/env bash
# CCA bootstrap for Linux/macOS; installed Bash and supported package manager required.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# No shell evaluation of repository content, no automatic package-manager installation.
find_python() {
  local p
  for p in python3 python python3.12 /opt/homebrew/bin/python3 /usr/local/bin/python3 /opt/homebrew/opt/python@3.12/bin/python3.12 /usr/local/opt/python@3.12/bin/python3.12; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -I -B -c 'import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
      command -v "$p"
      return 0
    fi
  done
  return 1
}
cca_manager() {
  case "$(uname -s)" in
    Darwin) if command -v brew >/dev/null 2>&1; then echo brew; else echo none; fi ;;
    Linux) if command -v apt-get >/dev/null 2>&1; then echo apt; elif command -v dnf >/dev/null 2>&1; then echo dnf; else echo none; fi ;;
    *) echo none ;;
  esac
}
cca_install_package() {
  local manager="$1" id="$2"
  case "$manager:$id" in
    brew:python) HOMEBREW_NO_AUTO_UPDATE=1 brew install python@3.12 ;;
    brew:git) HOMEBREW_NO_AUTO_UPDATE=1 brew install git ;;
    apt:python) if [ "$(id -u)" -eq 0 ]; then apt-get install -y --no-upgrade python3; else sudo apt-get install -y --no-upgrade python3; fi ;;
    apt:git) if [ "$(id -u)" -eq 0 ]; then apt-get install -y --no-upgrade git; else sudo apt-get install -y --no-upgrade git; fi ;;
    dnf:python) if [ "$(id -u)" -eq 0 ]; then dnf install -y python3; else sudo dnf install -y python3; fi ;;
    dnf:git) if [ "$(id -u)" -eq 0 ]; then dnf install -y git; else sudo dnf install -y git; fi ;;
    *) echo "BLOCKED: unsupported package manager or package" >&2; return 2 ;;
  esac
}
cca_git_ready() { command -v git >/dev/null 2>&1 && git --version >/dev/null 2>&1; }
cca_codex_ready() { command -v codex >/dev/null 2>&1; }
cca_setup_skill() {
  local python="$1" plan sha
  plan="$("$python" -I -B "$ROOT/tools/setup_skill.py" --user)"
  sha="$(printf '%s' "$plan" | "$python" -I -B -c 'import json,sys; p=json.load(sys.stdin);print(p["plan_sha256"])')"
  "$python" -I -B "$ROOT/tools/setup_skill.py" --user --apply --approve-sha "$sha"
  echo 'CCA installed. Restart Codex if needed, then select $claude-to-codex-adapter-cca.'
}
cca_bootstrap() {
  local preview="${1:-}" python manager git_ok codex_ok answer pkg
  [ "$preview" = "" ] || [ "$preview" = "--plan-only" ] || { echo 'Usage: bash install.sh [--plan-only]' >&2; return 2; }
  python="$(find_python || true)"
  manager="$(cca_manager)"
  git_ok=no; if cca_git_ready; then git_ok=yes; fi
  codex_ok=no; if cca_codex_ready; then codex_ok=yes; fi
  local -a missing=()
  [ -n "$python" ] || missing+=(python)
  [ "$git_ok" = yes ] || missing+=(git)
  printf 'CCA %s bootstrap\n' "$(cat "$ROOT/VERSION")"
  printf 'Python: %s\nGit available: %s\nCodex available: %s\nPackage manager: %s\n' "${python:-MISSING or incompatible}" "$git_ok" "$codex_ok" "$manager"
  printf 'Missing packages: %s\n' "${missing[*]:-none}"
  printf 'Skill target: %s/.agents/skills/claude-to-codex-adapter-cca\n' "$HOME"
  echo 'Approval covers only missing packages from the existing package manager and this skill. Linux package installs may require sudo and system package changes. No automatic approval of OS prompts. Package managers may install or update required dependencies; CCA does not request an unrelated upgrade.'
  echo 'License information: https://docs.python.org/3/license.html ; https://git-scm.com/about/free-and-open-source'
  [ "$codex_ok" = yes ] || { echo 'BLOCKED: Codex is required. No changes made.'; return 2; }
  [ ! -e "$HOME/.agents/skills/claude-to-codex-adapter-cca" ] && [ ! -L "$HOME/.agents/skills/claude-to-codex-adapter-cca" ] || { echo 'BLOCKED: existing skill; refuse overwrite.'; return 2; }
  if [ "${#missing[@]}" -gt 0 ] && [ "$manager" = none ]; then echo 'BLOCKED: no supported existing package manager. No changes made.'; return 2; fi
  if [ "$preview" = "--plan-only" ]; then echo 'PLAN_ONLY: no changes made.'; return 0; fi
  read -r -p 'Approve this exact installation plan? [y/N] ' answer || { echo 'DECLINED: no changes made.'; return 0; }
  case "$answer" in y|Y|yes|YES|Yes) ;; *) echo 'DECLINED: no changes made.'; return 0;; esac
  for pkg in "${missing[@]}"; do cca_install_package "$manager" "$pkg" || { echo 'BLOCKED: package manager failed; no skill installed.'; return 2; }; done
  if [ "$manager" = brew ]; then
    # The versioned formula may not provide an unversioned executable on PATH.
    export PATH="$(brew --prefix 2>/dev/null)/opt/python@3.12/libexec/bin:$PATH"
  fi
  hash -r
  python="$(find_python || true)"
  if [ -z "$python" ] || ! cca_git_ready; then echo 'BLOCKED: prerequisite remains unavailable. No skill installed.'; return 2; fi
  cca_setup_skill "$python"
}
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then cca_bootstrap "$@"; fi
