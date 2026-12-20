---
name: compound
description: Record a problem we just solved in docs/solutions/ so the next agent or person solves it in minutes. Use after fixing a non-obvious bug, crash or tooling quirk.
argument-hint: "[optional hint about the fix]"
---

# Compound

Context hint: $ARGUMENTS

1. From this conversation, identify the problem: the symptom someone would search for (exact error text if any), the root cause, and the fix.
2. Search `docs/solutions/` for an existing entry. If one covers it, update that file instead of adding another.
3. Otherwise write `docs/solutions/YYYY-MM-DD-<kebab-slug>.md`:

```markdown
---
title: <short problem statement>
area: <gameplay | rendering | input | data | tests | tooling | other>
symptoms: ["<exact error text or observable symptom>"]
---

## Symptom
## Root cause
## Fix
## How to prevent it
```

4. If the prevention is a rule every agent should follow, propose a one-line addition to `AGENTS.md` and ask before adding it.
