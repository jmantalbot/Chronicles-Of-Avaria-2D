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
5. **Screenshots.** For any visible change, pick the screenshots from `.agent-artifacts/<branch>/` that show it best (about 3 to 8; one for each new place, screen or effect). Copy them to `docs/screenshots/<topic>/` with plain names and commit them. `gh` can't upload images, so the PR shows them from the repository.
6. **Push:** `git push -u origin <branch>`. If SSH is refused (`Permission denied (publickey)`), push over HTTPS with the GitHub CLI's login: `git -c credential.helper= -c credential.helper='!gh auth git-credential' push -u https://github.com/jmantalbot/MetroidVania.git <branch>`.
7. **Open the PR** with `gh pr create --base main --title "<imperative summary>" --body-file <tmpfile>`, body:

```markdown
## What changed
<bullets: behaviour, not file lists>

## Why
<the problem or plan this serves; link docs/plans/... if any>

## Verification
<lint result; tests passed with counts>

### Screenshots
<required for visible changes, one per line, pinned to the pushed commit so they outlive the branch:
**<what it shows>**
![<what it shows>](https://raw.githubusercontent.com/<owner>/<repo>/<commit sha>/docs/screenshots/<topic>/<name>.png)
or "Nothing visible changed">

## Playtest
<the human checklist from /validate, unticked>

## Art still needed
<PNGs to draw, or "None">

## Review
<P2/P3 findings left open, or "No open findings">
```

End the body with the attribution line from the session's instructions, if one is set.

8. **Check the images:** each URL must answer 200 (`curl -sI <url>`). Fix the body with `gh pr edit --body-file` if one doesn't.
9. Give the user the PR link. **Don't merge it**: merging is the user's call.
