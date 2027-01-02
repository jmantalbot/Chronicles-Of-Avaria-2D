# 0005: Weak points, openings and bonds

**Date:** 2026-12-31. **Status:** accepted.

## Context
Pressing Fight won every battle. The author wants fights to be relatively difficult, won by the right party and good skills, in the spirit of Persona and Metaphor: ReFantazio.

## Decision
- Every harm has a **kind** (cut, pierce, blunt, fire, water, wind, earth). Enemies list what they are `weak` to and what they `resist`.
- A skill, word or bond that hits a weak point, or any critical hit, knocks a foe **down** until its next turn and gives the striker **another turn**. A plain Fight does more harm to a weak point, but doesn't knock down.
- With every foe down, the party may **Rush**: one blow at all of them from everyone.
- **Bonds** (`data/bonds.json`) are moves for two: both pay MP, and the partner gives up their next turn. Each pair in the party has one.
- **Boosts and ailments** (`data/conditions.json`) last a few turns and never outlast the battle. Enemies marked `steady` can't be made to lose a turn.
- Enemies have one **trick** besides their blows, and bosses keep their warned `heavy` blow.
- Weaknesses are found by trying, and remembered in the save.
- Skills cost MP, and Defend gives a little back.

## Consequences
- A new skill, word, bond or enemy trick is a JSON entry. Words must be real words of the Lingua Eldera (`glossary.md` in the 3D project).
- Numbers are tuned so that only pressing Fight loses on most roads. Changing a stat in `data/enemies.json` changes that balance.
