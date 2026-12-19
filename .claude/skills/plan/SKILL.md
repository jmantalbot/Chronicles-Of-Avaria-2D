---
name: plan
description: Turn a feature idea, bug or design request into a written plan in docs/plans/ before any code is written. Use for anything bigger than a one-file fix.
argument-hint: "[feature, bug or idea]"
---

# Plan

<request>$ARGUMENTS</request>

If the request is empty, ask what to plan and stop.

## 1. Understand

- Read `AGENTS.md`, and search `docs/solutions/` and `docs/decisions/` for anything related.
- If the work touches story, characters, places, spells or items, read the relevant files in `C:\dev\Chronicles-of-Avaria\docs\lore\`.
- If the request is ambiguous in a way that changes the design, ask up to three focused questions, then wait. Otherwise state your assumptions and continue.

## 2. Write the plan

Write `docs/plans/YYYY-MM-DD-<kebab-topic>-plan.md` (today's date):

```markdown
# <Title>

## Goal
One paragraph: what the player experiences when this is done.

## Lore
Canon this relies on, and any new lore it needs. "None" if not applicable.

## Design
How it works in game terms: rules, numbers, edge cases, failure states.

## Code Changes
Files to add or change under game/, with the responsibility of each.

## Data
New or changed entries in data/ (JSON) and maps.

## Art
PNGs the user needs to draw (name, size, layout), or "None: placeholders are fine".

## Tasks
- [ ] Ordered checklist, each task small enough to test on its own.

## Verification
- Tests to add (file and test name) and the rule each guards.
- Playtest steps for a human: what to do in game and what should happen.

## Risks
What could go wrong and how we'll know.
```

## 3. Hand back

Give the user the plan's path and a three-line summary. Ask whether to proceed with `/implement <plan path>`.
