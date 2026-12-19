#!/usr/bin/env bash
# PreToolUse (Bash). Exit code 2 blocks the command and shows stderr to Claude.
#   - No commits or pushes to main: work goes on a branch and lands through a PR.
#   - No commit unless lint and tests pass.

input=$(cat)
cmd=$(echo "$input" | grep -o '"command"[[:space:]]*:[[:space:]]*"[^"]*' | head -1)
echo "$cmd" | grep -qE 'git (commit|push)' || exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 0

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)

if echo "$cmd" | grep -qE 'git push' && echo "$cmd" | grep -qE '(^|[ :])main([ "]|$)'; then
  echo "Blocked: don't push to main. Push your branch and open a PR with /create-pr." >&2
  exit 2
fi

if echo "$cmd" | grep -qE 'git commit'; then
  if [ "$branch" = "main" ]; then
    echo "Blocked: you're on main. Create a branch first (git switch -c feature/<topic>), then commit." >&2
    exit 2
  fi
  py=".venv/Scripts/python.exe"; [ -x "$py" ] || py=".venv/bin/python"
  [ -x "$py" ] || exit 0  # no venv yet: CI still checks
  if ! out=$("$py" -m ruff check . --output-format concise 2>&1); then
    printf "Blocked: lint failed. Fix these (or run ruff check --fix):\n%s\n" "$out" | head -30 >&2
    exit 2
  fi
  if ! out=$("$py" -m pytest -q -p no:warnings 2>&1); then
    printf "Blocked: tests failed.\n%s\n" "$(echo "$out" | tail -30)" >&2
    exit 2
  fi
fi
exit 0
