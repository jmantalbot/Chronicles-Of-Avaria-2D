---
name: create-pr
description: Push the current branch and open a GitHub pull request with what changed, why, and the evidence from /validate and /review. Always use this instead of a raw `gh pr create`.
argument-hint: "[optional extra context]"
---

# Create PR

1. **Not on `main`.** If you are, stop: move the work to a branch (`git switch -c feature/<topic>`) before going on.
2. **Clean tree.** Commit or ask about any uncommitted changes.
3. **Evidence.** If `.agent-artifacts/<branch>/validation.md` is missing or older than the last commit, run `/validate` first. Failing lint or tests stops here.
4. **Single purpose.** If the branch mixes unrelated changes, suggest splitting it.
5. **Push:** `git push -u origin <branch>`. If SSH is refused (`Permission denied (publickey)`), push over HTTPS with the GitHub CLI's login: `git -c credential.helper= -c credential.helper='!gh auth git-credential' push -u https://github.com/jmantalbot/MetroidVania.git <branch>`.
6. **Open the PR** with `gh pr create --base main --title "<imperative summary>" --body-file <tmpfile>`, body:

```markdown
## What changed
<bullets: behaviour, not file lists>

## Why
<the problem or plan this serves; link docs/plans/... if any>

## Verification
<lint result; tests passed with counts; screenshots for visible changes>

## Playtest
<the human checklist from /validate, unticked>

## Art still needed
<PNGs to draw, or "None">

## Review
<P2/P3 findings left open, or "No open findings">
```

End the body with the attribution line from the session's instructions, if one is set.

7. Give the user the PR link. **Don't merge it**: merging is the user's call.
