# Game state and scene jumps (B7)

Written 2026-12-07 by worker B. Addresses are image offsets; `X+0x..` are byte offsets in an object.
**V** = verified in code, **I** = inferred. **None of the jumps below has been run.**

## Finding the objects (V)

`g_myApplet` (data symbol at `0x465268`) holds `App*`; `App+0` is `GameClass*`. All fields are zero or
absent until `GameClass::Initialize` has finished.

| Object | At |
|---|---|
| `MenuClass` | `GameClass+0x34460` (first byte non-zero = menu open) |
| `FieldClass` | `GameClass+0x350d0` |
| `BattleClass` | `GameClass+0x44d80` |
| characters | `GameClass+0x1a180`, stride 0x4c4 |

## Main scene (V)

| Field | Meaning |
|---|---|
| `GameClass+0x175f8` | current scene: **0 boot, 1 title, 3 field, 4 battle, 6 error** (read this to know where a test is) |
| `+0x175fc` | previous scene |
| `+0x17600` | requested scene; applied by `ChangeMainFunc` at the end of the tick |
| `+0x17604` | byte: re-initialise even if the scene is the same |
| `+0x17618` | byte: wipe running (scene logic is paused meanwhile) |
| `+0x17634` | sub-state of boot / title (title: 3 = menu ready) |

Writing `+0x17600` alone runs the scene's init, but field and battle need data set up first, so use the
functions below.

## Field sub-mode (V; names are the game's own, from `GetModeName` `0x3b2408`)

Current `FieldClass+0xc18`, requested `FieldClass+0xc20` (`SetNextMode(mode)`, `0x3b1a84`). High 16 bits =
group:

| Value | Group |
|---|---|
| 0x1000x | init: 0 new map, 1 load, 2 continue, 3 reload |
| 0x2xxxx | main (walking) |
| 0x3000x | menu pause (0 select, 1 edit, 2 shop, 3 name input, 4 help, 5 save) |
| 0x4000x | battle pause (the transition into battle) |
| 0x5xxxx | connect pause (store) |
| 0x6xxxx | scene pause |
| 0x10000x | end (to title, web, inherit) |

Current map id: `FieldClass+0xdc10`. Current scenario: `GameClass+0x19fe0`.

## Forcing a scene

All are guest function calls made from the host **between logic ticks**, on the game thread. Starting from
the title in its ready state is enough: `TitleSceneInit` has already set up new-game party data (V for the
calls, I that it suffices).

### Field, any map
`SetMapChange(field, 0, mapId, -1, x, y, dir, false, false)` (`0x3afde4`).

- New game itself is `FieldMapStart(field, mapId, true)` (`0x3afd10`) with `mapId` = the 32-bit value at
  `GameClass+0x1a0ac` (read from the start data). Use that as the first test map.
- The last argument chooses a wipe (true) or an immediate change.
- `x`, `y`, `dir` of 0 are what new game passes; a map's script normally places the player (I).
- An arbitrary map id may belong to another scenario or expect story flags; not checked.

### Battle (from the field)
Battles are started by the map script: command 0x50 (`ScriptEncount`, `0x3bcd6c`), its only caller. To do the
same from outside, while the field is in its main group:

1. `BattleClass::InitDropData(battle)` (`0x39c920`)
2. `BattleClass::InitAppearEnemy(battle)` (`0x382418`)
3. `BattleClass::LoadFormation(battle, formationId)` (`0x3aba3c`)
4. `FieldClass::SetNextMode(field, 0x40000)` (`0x3b1a84`)

The field then plays the transition, switches to scene 4, and after the battle reloads the map.

- A formation id with no entry in the current scenario's table does nothing in `LoadFormation`, so start
  with a small id and check `BattleClass+0x8bc4` and that enemies appear.
- `ScriptEncount` also sets battle options at `GameClass+0x4cb44` (formation id), `+0x4cb48..0x4cb5c`
  and `+0x4cb68` (flag bits). Zero is probably an ordinary battle (I); their meaning was not traced.
- An encounter effect type at `FieldClass+0xfb8c` is optional.

### Menu
In the field: `SetNextMode(field, 0x30000)`, which is what walking code does to open it (V). From the title,
only the help page (button, see FLOW.md).

## Save files as a route

See SAVES.md (B18). Cheapest: the game writes an automatic suspend save (slot 15) on every map entry, so a
`save.bin` copied after a run reached the world map restores map, position and NPCs with title **Resume**.
A normal slot stores only the map id (no x/y).
