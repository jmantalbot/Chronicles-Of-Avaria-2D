---
name: implement
description: Execute a plan file from docs/plans/ (or plain instructions) on a branch, in small phases, testing after each and committing as it goes. No PR creation.
argument-hint: "[docs/plans/...-plan.md or instructions]"
---

# Implement

<input>$ARGUMENTS</input>

- **A path ending in `-plan.md`:** read the whole plan. If it doesn't exist, stop and say so.
- **Text:** treat it as the task and break it into a checklist first.
- **Empty:** infer the task from the conversation; if you can't, ask.

## Rules

1. **Branch first.** If on `main`, `git switch -c feature/<kebab-topic>` (or `fix/<kebab-topic>` for a bug). Never commit to `main`; the git-gate hook blocks it.
2. **Phases of at most 5 files.** After each phase:
   - Lint: `.venv/Scripts/python -m ruff check .`
   - Test: `.venv/Scripts/python -m pytest -q`
   - Fix failures before moving on. If a fix fails twice, stop and re-read (see "Two strikes" in `AGENTS.md`).
   - Commit with a specific imperative message.
3. **Add tests with the code.** A new rule in `game/battle/rules.py` gets a test in `tests/test_rules.py`; new content in `data/` must pass `tests/test_data.py` (extend it if it adds a new kind of reference).
4. **Tick off tasks** in the plan file (`- [x]`) as they finish, and commit the plan with the code.
5. **Content is data.** Numbers and words go in `data/`, not in Python.

## Finish

Report: tasks done, files changed, lint and test results (with test counts), and any art the user still needs to draw. Suggest `/validate`, then `/review`.
