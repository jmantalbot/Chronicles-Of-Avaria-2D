# Burdens and Bear the Cost

**Status:** draft. Nothing here is built. Numbers are starting points for the simulator, and the author's decisions so far are under "Decided".

## Goal

The strongest moves in battle ask a question: who pays for this? The player can have the speaker carry the cost alone, ask the others to share it, or hold back. Outside battle, each companion carries something of their own. The player can notice it, walk with them through a short personal quest (a **Burden**), and give something up to help. Someone you helped will carry more for you in battle.

One idea joins both halves: **you learn what someone carries, and then they carry something for you.**

We build it in two steps and stop to play after each one:

1. **Bear the Cost**, as a prototype on five existing moves.
2. **One complete Burden**, Eric's.

Other Burdens, and the rest of the Eight Paths, wait until those two have proved themselves.

## Lore

### Canon this relies on

- "To every act of magic, there is a cost." A spell draws on the speaker's body, and too much can kill (`glossary.md`, "The cost").
- **Eric** (`characters.md`): orphaned at eight and a fisherman since about twelve. He stole to survive, gave it all back, and was shunned anyway. He resents Vithia favouring Jason. In Volume II he confesses lifelong jealousy, and that he still loves Amelia.
- He has already told the party he had to steal (`band_of_brothers`, chapter XXIV). Giving it all back is not mentioned there.
- Jason has passed two paths by the end of Volume I: **Fida** (Faith, chapter XV) and **Vika** (Life, chapter XVIII). Vithia swears him to secrecy about the cave, so the other characters must not mention it.
- Katelyn is ill for the whole of Volume I.

### Decided by the author (31 December 2026)

1. The cost of **Eldera** falls on the speaker alone. Only trained skills can be shared.
2. Eric no longer steals, and nobody accuses him of it. His Burden is about the village he believes mistreated him.
3. The name "Burden" stays.

### New lore that still needs the author's approval

1. The outline of Eric's four scenes below.
2. What Faith and Life do in battle.

### What the player must not learn in Volume I

Eric's feelings for Amelia, and his coming betrayal. His Burden tells the truth about his grudge against the village, and leaves one thing unsaid. The game never warns the player, and no menu text may hint at it. Mark's text must not give him away either.

## Design

### Bear the Cost

Five moves the party already has gain a **toll**: Jason's *Finish It* and *Ircta*, Collin's *Long Shot*, Serpirca's *Undertow* and Mark's *From Behind*. They keep their MP cost. After choosing the move and target, a small menu asks **Who carries it?**

| Choice | The move | The speaker pays | Others |
| --- | --- | --- | --- |
| **Hold Back** | Exactly as strong as today | Nothing | Nothing |
| **Alone** | 1.6 times as strong | 45% of max HP | Nothing |
| **With (name)** | 1.6 times as strong | 20% of max HP | That person pays in their own way |
| **Everyone** | 1.6 times as strong | 10% of max HP | Everyone able pays in their own way |

*Ircta* is Eldera, so its menu offers only **Hold Back** and **Alone**: the speaker always pays for a word.

Because Hold Back is today's move, nothing gets weaker and the current balance is the floor.

**Each person carries it in their own way:**

| Who | How they carry it | Why |
| --- | --- | --- |
| Jason | 20% of his HP | He just takes it |
| Collin | Gives up his next turn | He stops to hold his brother up |
| Eric | 15% of his HP, and his strength goes up | He turns hurt into anger |
| Katelyn | 6 MP | She is ill, and has no blood to spare |
| Vithia | 15% of his HP | |
| Serpirca | 10% of her HP | She is very large |
| Mark | 12% of his HP, and only offers while above half health | He offers when it is easy |
| Amelia | 6 MP | Taking on pain comes later, in Volume III |

The menu always shows the real price before the player confirms, for example `With Collin: loses a turn`.

**Rules and edge cases**

- The speaker can be knocked out by the toll, as with words today. The menu marks that choice clearly. The move still lands first.
- A helper is never knocked out by helping. Anyone who would drop below 1 HP, lacks the MP, is bound, or has already given up their turn is not offered.
- Those waiting in reserve can't help.
- When Jason fights alone, only Hold Back and Alone appear. Hold Back is first in the menu, so confirming twice behaves as it does today.
- Lessons (`sparring`) and bonds don't use tolls. A bond already has two people paying.
- Cancel goes back to choosing the target, with nothing spent.
- If the move earns another turn by hitting a weak point, a helper who gave up a turn still loses it.

### The Eight Paths

Each path permanently changes the rule. Only the first two are built now.

| Path | Effect | When |
| --- | --- | --- |
| **Fida** (Faith) | Once a battle, a toll that would knock Jason out leaves him at 1 HP | Volume I, flag `faith_door` |
| **Vika** (Life) | When Jason's toll is shared, each helper is also cured of one ailment | Volume I, flag `life_door` |
| Espirita, Opus, Facta, Potencia, Morta, Corona | To be designed with their volumes | Volumes II to V |

### Burdens

Each Burden has up to four parts: **Notice, Walk, Cost, Carried**. There is no quest marker. A part is open only while the story leaves the player free and that person is present. Missing a part closes the rest of that Burden. It costs the player the reward and nothing else, and the main story never refers to it as something missed.

Choices are remembered as flags. No choice is marked right or wrong, and no points are shown.

**Finishing a Burden** improves how that person carries a toll. For Eric: once a battle he can take the **whole** toll, so the speaker pays nothing and Eric pays 30% of his HP.

### Eric's Burden: "The Village"

Sealenski fed Eric as an orphan, and never let him forget it. He gave back everything he took as a boy, and they shunned him anyway. He isn't a thief now. What he carries is the grudge.

Scene outlines only. Dialogue written during the build is placeholder text, listed in `data/placeholders.json` for the author to replace, and checked by `lore-keeper`.

| Part | Where and when | What the player does | What it shows |
| --- | --- | --- | --- |
| **1. Notice** | Qantan, after the horses are bought and before leaving | Eric isn't with the others. Find him in the market | He is buying bread for a child the stalls keep chasing off. He is sharper about it than he needs to be |
| **2. Walk** | Hinshawt camp, by the stream, before packing up | He teaches Jason to spear fish. Stand perfectly still until he says so | He paid the village back, and they still looked at him the same way. Jason grew up there too, and never noticed |
| **3. Cost** | Macafir, while Jason is writing his letters home | Eric wants nothing said about him in them. Choose: **"They were wrong"** or **"Let them see who you are now"** | See below |
| **4. Carried** | Liva, by the canals, before the palace | He asks to talk before everything changes. Listen | He says he'll carry whatever Jason needs. He starts to say something else, and doesn't |

**The choice in part 3.** Saying the village was wrong stands by Eric, but it feeds the grudge, and Collin, who loves that village, overhears. Writing home about him is hopeful, but to Eric it sounds like one more person taking their side. Both choices lead to part 4, with different lines, and both earn the reward. Volume II can look at the flag.

**In Volume II**, when Eric turns, his whole-toll move and his bonds go dark in the menu without explanation. That is a note for later, not part of this build.

## Code Changes

- `game/battle/rules.py`: `TOLL_*` constants; `helpers(user, party)`; `pay_toll(user, bearers)`; a strength factor passed to `use_skill` and `speak`; the two path effects.
- `game/scenes/battle.py`: a "who carries it" submenu between `aim`/`update_target` and `carry_out`. It must work for single and group targets.
- `game/state.py`: a helper's way of carrying, read from `data/party.json`, with the improved version once its flag is set. What is used once a battle is reset by `settle`.
- `game/scenes/overworld.py`: a `choose` step that shows the options, then plays the chosen option's steps.
- `game/scenes/dialogue.py`: a small choice box under the last line, using `ui.Menu`.
- `game/jump.py`: when replaying the story for the Chapters menu, take the first option of each `choose`.
- `docs/decisions/0006-burdens-and-tolls.md`: a new decision record. ADR 0002 says story scenes have no branches, and this changes that in one limited way: a choice plays its own steps and then rejoins the scene.

No new save fields are needed: progress and choices are flags, which are already saved.

## Data

- `data/skills.json`, `data/eldera.json`: `"toll": true` on the five moves.
- `data/party.json`: `"bears": {...}` for each member, and for Eric `"bears_after": {"flag": ..., ...}`.
- `data/tolls.json`: every label and message, since player-facing text belongs in `data/`.
- `data/story/burden_eric.json`: the four parts, loaded after the chapters so that the main story always wins a shared trigger.
- `data/maps/`: a stall keeper and child in Qantan, and Eric where each part needs him, shown only while that part is open.

The `choose` step:

```json
{"choose": [{"say": "They were wrong.", "do": [{"set": "village_was_wrong"}]},
            {"say": "Let them see who you are now.", "do": [{"set": "wrote_home_of_eric"}]}]}
```

The choices in the example are placeholder text too.

## Art

None: placeholders are fine. The child and stall keeper use the generated character looks. Sharing a toll uses the existing "cast" and "guard" poses.

## Tasks

**Step 1: Bear the Cost** (branch `feature/bear-the-cost`, its own pull request)

- [x] Author decides who pays for Eldera: the speaker alone
- [ ] Author approves Faith and Life
- [ ] ADR 0006
- [ ] Toll rules and tests in `rules.py`, with no screen yet
- [ ] Simulate: today's play against each choice, on every road and boss
- [ ] The "Who carries it?" menu, with screenshots at two, three and four fighters
- [ ] Each member's way of carrying, and its messages
- [ ] Faith and Life
- [ ] One short line of teaching the first time a toll move is used
- [ ] **Stop and playtest.** Go on only if it is fun

**Step 2: Eric's Burden** (branch `feature/burden-eric`, its own pull request)

- [ ] Author approves the outline of Eric's scenes
- [ ] The `choose` step, its data checks, and `jump.py`
- [ ] Part 1, then parts 2, 3 and 4, each playable before the next is started
- [ ] Eric's improved way of carrying
- [ ] `lore-keeper` on all dialogue, then the author reads it
- [ ] **Stop and playtest.** Then decide whose Burden is next

## Verification

**Tests to add**

| File | Test | Rule it guards |
| --- | --- | --- |
| `tests/test_tolls.py` | `test_holding_back_is_the_move_as_it_was` | Today's balance stays as the floor |
| | `test_helping_never_knocks_anyone_out` | Helpers stay at 1 HP or more |
| | `test_only_those_able_to_help_are_offered` | Bound, spent, fallen and reserve members are left out |
| | `test_eldera_is_never_shared` | The speaker pays for a word |
| | `test_cancelling_spends_nothing` | No MP, HP or turn is lost |
| | `test_faith_saves_jason_once_a_battle` | Fida works once, and again next battle |
| | `test_a_toll_fits_on_the_screen` | Labels fit for every possible party |
| `tests/test_burdens.py` | `test_each_choice_plays_and_rejoins` | Both options reach part 4 |
| | `test_the_story_plays_without_the_burden` | Skipping it never blocks the main story |
| | `test_a_missed_part_closes_quietly` | No dead NPCs or triggers are left behind |
| `tests/test_data.py` | Look inside `choose` steps | Ids, flags and speakers there are checked too |

**Simulator targets**

- Roads and bosses at the intended level stay as winnable as now, or up to 10 points easier. The Leviathan is at 65% and the Pirate King at 90%.
- In good play, no single choice is picked more than about 70% of the time. If one is, the choice isn't real and the numbers need work.

**Playtest**

- [ ] Did you ever stop and think before choosing who carries it?
- [ ] Did you ever bring someone because of how they carry a toll?
- [ ] Did the extra menu ever annoy you?
- [ ] Did you find part 1 of Eric's Burden without being told?
- [ ] In Macafir, did you hesitate?
- [ ] After part 4, do you like Eric more?

## Risks

| Risk | How we'll know | What we'd do |
| --- | --- | --- |
| Battles get slower | The menu annoys you in the playtest | Remember the last choice, or ask only when a toll matters |
| One choice is always best | The simulator's 70% check | Change the numbers; don't add more rules |
| Too many systems with weak points, Rush and bonds | New players ignore tolls | Introduce them later, in chapter XIV, when Jason learns *Ircta* |
| Full strength makes bosses easy | The simulator | Lower 1.6, before touching the bosses |
| Players miss Eric's Burden completely | You miss part 1 yourself | Have Collin ask where Eric is |
| The quest hints at the betrayal | A reader who hasn't read Volume II guesses | Cut the unsaid line in part 4 |
| The quest contradicts the books | `lore-keeper` and the author | Change the quest, never the canon |

## Open questions for the author

1. Does the outline of "The Village" fit Eric, and does either answer in part 3 ring false?
2. Are the effects of Faith and Life right for those paths?
