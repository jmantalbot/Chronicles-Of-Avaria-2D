# 0006: MP runs out, and great moves have a toll

**Date:** 2026-12-31. **Status:** accepted.

## Decision
- Every word of Eldera takes MP first. Each missing point takes 2 HP from the speaker, who can fall. The menu shows both.
- Words are dear (9 to 24 MP) and strong. MP comes back from rest and from Dried Fish. Defending gives none, and a new level gives only the MP it adds.
- A move with `"toll": true` in `data/skills.json` or `data/eldera.json` asks who carries it. Holding back is the move at its plain strength, for free. The ways to pay and their prices are in `data/tolls.json`; how each member helps is `"bears"` in `data/party.json`.
- A word's toll can never be shared: the cost falls on the speaker (the author's ruling).
- Helping never knocks anyone out.

## Why
"To every act of magic, there is a cost." MP that refills by waiting costs nothing, and longer stretches of fighting need something that runs down.

## Consequences
- A new party member needs `"bears"`.
- Holding back is the floor for balance: tune `"power"` in `data/tolls.json` before touching a boss.
