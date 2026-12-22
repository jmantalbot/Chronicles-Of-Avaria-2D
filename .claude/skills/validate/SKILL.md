---
name: validate
description: Prove a change works. Runs lint and the test suite, plays the game headlessly and screenshots changed screens, and writes a playtest checklist. Use after implementing and before creating a PR.
argument-hint: "[plan path | nothing for the current branch]"
---

# Validate

<input>$ARGUMENTS</input>

Evidence goes in `.agent-artifacts/<branch>/` (gitignored); `/create-pr` reads it.

## 1. Work out what changed

`git diff --name-only main...HEAD` plus uncommitted changes. If a plan path was given, use its **Verification** section as the checklist.

## 2. Lint and test

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Read the pass/fail counts. **Zero tests collected is a failure**, not a pass. A failure ends validation: report the first real error (file, line, message).

## 3. See it

For any visible change, drive the game headlessly (`SDL_VIDEODRIVER=dummy`, as `tests/test_smoke.py` does) to the changed screen and save a screenshot with `pygame.image.save(app.screen, ...)` into `.agent-artifacts/<branch>/`. Look at each screenshot before claiming the change looks right. The best of them go in the PR (`/create-pr`), so give them plain names and take at least one of each new place, screen or effect.

## 4. Playtest checklist

For feel-based changes (movement, battle pacing, menus), write the exact steps a human should take after `.venv\Scripts\python main.py` and what they should see. Agents can't judge game feel; say so rather than claiming it works.

## 5. Report

Save a summary to `.agent-artifacts/<branch>/validation.md`: lint result, tests passed/failed, screenshots taken, and the playtest checklist. Print the same summary for the user.
