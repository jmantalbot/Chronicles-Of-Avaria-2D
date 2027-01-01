# Dungeons

**Status:** built, with two places the author chose instead of the Hinshawt working below: the Hinshawt Volcano (Chapter XI) and the mountain road to the golden bridge (Chapter VII). Both are on the story's path, not optional. ADR 0007 records the rules as built. What follows is the original draft.

## Goal

A longer stretch of fighting where what you spend in one battle matters in the next. The player goes in with a full party and a full bag, decides what each fight is worth, finds one place to rest, and reaches the end worn down but ready, or turns back.

## Lore

Canon used: dwarves come from Hinshawt (`factions.md`), and the party camps and rides there in Chapter X.

New lore that needs the author's approval: **an old dwarf working in the Hinshawt hills**, long empty of dwarves. No canon names one. The Eight Paths caves stay as they are: they are trials, not dungeons.

## Where things stand

- Words now cost 9 to 24 MP, and MP comes back only from rest and Dried Fish. Without MP a word takes double in HP.
- Simulated, without items, a typical party lasts **about 4 fights in a row** on most roads, and has about a third of its MP left after three.
- Roads roll random fights in tall grass and can be crossed in two or three, so none of this is felt yet.
- Items only work in battle, so there is no way to recover between fights.

## Design

**Foes you can see.** They stand or pace in the rooms, and touching one starts the fight. Random fights can't be planned for, and planning is the point. Some block the way, and some guard a side room and can be left alone.

**Length.** 8 to 10 fights in all, of which 5 or 6 are needed to reach the end. That is more than a party can take in one go, so the fire, the bag and the side rooms all matter.

**One fire.** About two thirds of the way in, there is one place to rest. It works once per visit: all HP, and **half** of everyone's missing MP. A camp talk plays there, and the player can save.

**Recovering between fights.** Items can be used from the pause menu. So can healing words and skills, at their usual cost: turning MP into HP is a choice worth having.

**Turning back.** The player can walk out at any time. Beaten foes return on the next visit, but opened chests and shortcuts stay. A shortcut near the fire leads back to the entrance, so a second try is shorter.

**Losing.** The party wakes at the entrance with half its Italos, as on the roads. Chests and shortcuts stay.

**The end.** A boss that tests what the dungeon taught, and a reward worth the trip.

**Optional.** The story never requires it, and nothing mentions it as missed.

### The first one: the old working at Hinshawt

Chapter X, off the Hinshawt fields, for a party of five at level 6.

| Part | What is there | What it asks |
| --- | --- | --- |
| The mouth | 1 easy fight | Shows that foes stand in the open |
| The upper gallery | 2 fights, and a side room with a chest and 1 more | Is the chest worth the MP? |
| The cart way | 2 fights, one weak to fire and one to blunt blows | Spend words, or the right fighter? |
| The fire | Rest, camp talk, save, and the shortcut out | Rest now, or after the next fight? |
| The deep gallery | 2 fights, and a harder optional one guarding Dried Fish | Enough left for the boss? |
| The end | The boss | Who carries the toll? |

Foes come from those already drawn, such as adders, bears and robbers. The boss needs a choice from the author.

### Later

The same rules could serve caves along the Mantaria cliffs (Chapters XIV to XVI, level 9 to 10) and the cells under Koraq (Chapter XXIII, level 12). In Volumes III to V, the Underground City, the Golden City and the Dark Elves' tunnels are dungeons that canon already supplies.

## Code Changes

- `game/scenes/overworld.py`: an NPC with `"foes"` starts a fight when touched, and is gone until the party leaves the dungeon.
- `game/state.py`: who has been beaten on this visit, and whether the fire is spent. Both are saved, and cleared on the way out.
- `game/scenes/pause.py`: use an item or a healing move on someone.
- `{"rest": 0.5}`: a story step that restores all HP and a share of the missing MP.
- An ADR for the dungeon format.

## Data

Maps for the dungeon's rooms, its chests and shortcut as existing `look` scenes, one boss in `data/enemies.json`, and one camp talk. All text is placeholder and goes in `data/placeholders.json`.

## Art

None needed: the cave tiles exist. Mine carts and timber props would help later (32x32).

## Tasks

- [ ] Author approves the place and the rules above
- [ ] Items and healing from the pause menu
- [ ] Foes that stand on the map, and remember being beaten
- [ ] The fire and the half rest
- [ ] The Hinshawt working, room by room, each playable before the next
- [ ] Simulate whole runs, then playtest

## Verification

- `tests/test_dungeons.py`: beaten foes stay gone until the party leaves; the fire works once a visit; chests and shortcuts stay; a save in the middle comes back the same; the way out is never blocked.
- Simulator targets at level 6: a party that plays well and rests reaches and beats the boss about 60 to 70% of the time on a first try. With no rest and no items, under 15%.
- Playtest: did you ever hold a word back for later? Did you ever turn round? Did it feel long, or just slow?

## Risks

| Risk | What we'd do |
| --- | --- |
| Running out of MP feels like a dull slog of plain blows | Cheaper skills before cheaper words; more Dried Fish on side paths |
| The player walks in and out to refill | Beaten foes return, and walking out does not rest anyone |
| Extra fights push levels too high | XP already shrinks for foes below the party's level; check with the levelling simulation |
