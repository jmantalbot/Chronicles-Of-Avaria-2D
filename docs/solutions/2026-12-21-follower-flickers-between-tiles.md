---
title: A follower's horse flickers to its standing frame at every tile
area: gameplay
symptoms: ["Collin's horse stutters while riding", "party followers glide or face the wrong way after a turn"]
---

## Symptom
While the party rides, the second horse shows its standing frame for one frame at each tile. When the leader doubles back, the follower keeps retracing old steps and rides through him.

## Root cause
Both finish a tile in the same frame. The leader picks his next step at the end of that frame, but followers only looked for theirs at the start of the next one, so they were drawn once with `moving = False`. Followers also indexed a list of every tile the leader had ever stood on, which includes detours he has since undone.

## Fix
`Overworld.fall_in()` runs again right after the leader steps, so followers set off in the same frame. Each follower keeps only the tiles between them and the leader (`path`); it is cut short when he turns back, and recalculated after a story scene moves someone.

## How to prevent it
`test_a_second_rider_keeps_pace_and_never_shares_a_tile` rides right, left and right again, and checks every frame. Anything that moves in step with the player must be started in the same frame as the player.
