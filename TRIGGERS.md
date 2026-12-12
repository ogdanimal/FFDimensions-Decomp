# How to reach untested code: shops, battle, item use (B20, answers for worker M)

Written 12-07 by worker B. V = read in code or decoded from the extracted pack, I = inferred, OPEN = not found. Nothing here was run.
Addresses are image offsets. Companion: SAVES.md "B20", EVENTS.md. `docs/decomp/evdump.py` (stdlib python, reads `orig/obb`) decodes the map scripts:
`evdump.py SCN MAP...` dumps events, `evdump.py --find TEXT SCN...` greps decoded lines (for example `--find "SHOP type=1" 0`).

## 0. Reading map scripts (how the ids below were found)

- Map files: `mpkh<scn>.dat` = index (byte 4/5/6 = field widths, byte 7 = number of `mpk<scn>_<g>.dat` files, then per file: u16 count, then
  `mapId, byteSize` pairs; maps are cut from the file in order). A map blob = `u32 infoSize, info, u8 eventCount, events` (EVENTS.md layout). `scn` is the
  scenario id (SAVES.md B20.a), 0 = prologue/Dawn chapter (maps 0..2901 + the common events in map 10000).
- Operand layouts found in `MoveScript` (V): `FLAG` 0x04 = mask, words (flagType, index, 0/1/2); `VARIABLE` 0x03 = byte1 source kind, mask@2, words dest type, dest idx,
  operator (0 = ,1 +,2 -,3 *,4 /,5 %,6 &,7 |,8 ^), a, b, long c; `IF` 0x3d = mask@1, left (kind@3, words@4,@6, long@8), right (kind@0xd, words@0xe,@0x10, long@0x12),
  op word@0x16 (0 ==, 1 !=, 2 >, 3 <, 4 >=, 5 <=, 6 &, 7 |), else-line word@0x18; kinds 1 flag(array, index), 3 variable(array, index), 9/10 constant, 2 bool;
  `CALL` 0x66 = mask@2, words (event id, line); `MAP_CHANGE` 0x41 = mask@1, words (map, layer, x, y, dir); `VAR_LIST` 0x6b = type@1, count@2, then (word idx, long value) pairs.
- **Common events** (event ids 256+ in map 10000 of every scenario): `CALL ev 260` = *go to map*: registers r0 = map, r1 = layer, r2 = x, r3 = y, r4 = direction,
  r5 = SE, r7 = fade; the script sets those with `VAR_LIST type 2` then calls 260. `CALL ev 257` = *start a battle* (r0 = formation id, r1..r6 = flags/bg). So a
  "map X" link in a script is "VAR_LIST type2 [0]=X [1]=0 [2]=x [3]=y [4]=dir; CALL 260".

## 1. Shops (answers c)

**"Seal mode" = the Sell screen (V).** "Seal" is the translators' word for sell. `MenuClass+0x40` is the shop state (`ShopFunc` `0x401b70`):
0 buy list (`ShopFuncItemBuySelect` `0x406c50`), 2 buy item count/confirm, 3 buy spell confirm, 4/5 buy done, **6 sell list (`ShopFuncItemSealSelect` `0x407478`),
7 sell count/confirm (`ShopFuncItemSealItem`), 8 sell done (`ShopFuncItemSealComplete`)**. `IsShopProcessSeal` is `state - 6 < 3`.
- Enter it: on the buy list, activate the **Sell tab, widget id 0x2711 (10001)**. In `ShopFuncItemBuySelect` only a *touch/click* sets `MenuClass+0xba8 = 0x2711`; the
  keypad branch only handles up/down, confirm (buy the highlighted row) and back, so **there is no keypad path to the Sell tab** (V; GAMEPAD.md lists the shop as keypad-capable
  for buying only). The tab works only if `MenuClass+0x300 == 1`, set when the shop opens (`InitMenuMode` mode 0xd) iff `GameClass::MakeList(4,..)` found at least one
  item with a non-zero entry in the bag order list (`GameClass+0x25340`): **the party must own at least one item** (any item: the list does not skip unsellable ones;
  flag `MenuClass+0x301` = any owned item with kind byte not 0xf/0x18 range, I: cosmetic).
- Price (V `GetItemSealPrice` `0x4066d8`): item price / 2 (arithmetic shift), or 1 if the item data bit `+0x26 & 0x10` is set; the sold item is removed with `AddItem(id, -n)`.
- So M's `sundries507` / `armorer503` fixtures only need the extra tap on widget 0x2711 (screen position of the "Sell" tab, not measured) to cover `ShopFuncItemSeal*`,
  `DrawShopItemSeal`, `DrawShopItemEtcRightSeal`, `IsShopProcessSeal`.

**How a shop's list is chosen (V).** Opcode `SHOP` 0x4f (`FieldClass::ScriptShop` `0x3bcc70`) stores into `GameClass+0x19ec4..`: byte[1] = **kind (0 = item shop,
1 = magic shop)** (`+0x19ec4`), word[2] = shop banner/message id (`+0x19ecc`, observed 28, 29, 38, 39), word[6] = constant 47, byte[8], byte[9] = count (`+0x19ec8`),
then count words = **item ids (kind 0) or magic ids (kind 1)** in display order (max 64, `+0x19ed8`). Nothing else decides the stock: it is exactly the list in the
script line, and the shop event's *appear conditions* decide whether the NPC exists. A magic purchase (kind 1) calls `LearnMagicGlobal`; "already known" is `IsLearnMagicGlobal`.
Buying stops at 99 owned (`0x62 < count`) or money < price (item price at record +0x14 of the item table; magic price = magic record +0x14 = 300 for the town spells).

**Shops of scenario 0 (V, decoded; positions are the NPC event cells, boot = select, so stand next to/below the counter and press confirm; the fixture
`armorer503` stands 2 tiles below its event cell (7,3) at (7,5) facing up):**

| Map | Event (cell) | Kind | Stock (ids) | Appears when |
|---|---|---|---|---|
| 503 | ev 2 (7,3) | items | 215, 235, 255, 275, 295, 315, 335 (shields/helmets/armour: Leather Shield first) | `flag5[10]==0` |
| 503 | ev 3 (9,3) | items | 1, 20, 21, 70, 85 (Knife ... weapons) | `flag5[10]==0` |
| 507 | ev 2 (3,3) | items | 420 Potion, 428, 432, 431, 426, 435 Tent | `flag5[10]==0` |
| 902 | ev 3 (26,14) | the same three lists, chosen by a script branch | | |
| 1900 | ev 5 (20,16) | items | 420, 428, 432, 431, 427, 426, 435 | none |
| 2301 | ev 10 (2,4) | items | same as 1900 | `flag1[201]==0` |
| 2303 | ev 2 (6,3), ev 3 (4,3) | items | weapons 2,21,22,70,85,115,135,155,190 / armour 216,236,...,395 | none |
| **2304** | **ev 1 (6,4)** | **magic** | **4 Slow, 5 Silence, 6 Mini (300 gil)** | none |
| **2304** | **ev 3 (3,4)** | **magic** | **28 Poison, 29 Sleep, 30 Toad (300 gil)** | none |
| 2517 | ev 2 (4,5) | 3 item lists + 1 magic list (4,5,6,28,29,30) chosen by script | | none |
| 2612 | ev 4 (4,4) | same pattern (items x3, magic 4,5,6,28,29,30) | | none |

**Is there a magic shop in town 1 (maps 500..508)? No (V):** the only shops there are 503 (armour, weapons) and 507 (sundries); 506 is the inn, 501 the town
gate. The first magic shops of scenario 0 are in the town of maps 2301..2304 (**map 2304, two NPCs**), later 2517 and 2612. Map 2304 has no appear condition,
so a plain save at scenario 0, map 2304 (any free tile next to the NPC; map 2304 needs a suspend/slot with that map id and a valid position) reaches
`ShopFuncItemBuyMagic`, `UpdateShopMemberAnimeOfMagic` and the learned-spell check. I: stand (6,6) facing up for ev 1 and (3,6) facing up for ev 3, as in the
armorer fixture (2 tiles below the event cell); if nothing opens, try y+1. Test the "already learned" branch by setting the spell's bit in
slot+0x16c8+bank*0x20 (SAVES.md B20.b).

## 2. Battle code (answers d)

### 2.1 BattleMenuEquipChange (corrected in B21: it is the Item command's equipment row, not the skill menu)
- The command named **Change (チェンジ, command-ability id 4)** is an unrelated command. The equip-change screen is **menu states 4 and 5** of `BattleClass+0x6e18`
  (`BattleMenuExec` `0x3861d8` case 4,5 tail-calls `BattleMenuEquipChange` `0x3954bc`; `BattleMenuDraw` `0x388740` draws states 4/5 itself).
  The state is set by `StartBattleMenuEquipChange` `0x392f60` (V: a write of `0x6e18` at its end).
- **Callers of `StartBattleMenuEquipChange` (V, all call sites in the image, via PLT):** `0x3928d4` in `StartBattleMenuSkill`; `0x3950e8` and `0x3951b8` in
  **`BattleMenuItem` `0x394f34`** (the item list); `0x3956f4`, `0x3957cc`, `0x3958ec` inside `BattleMenuEquipChange` itself (hand switch / re-entry).
  `BattleMenuEquipChange` has one caller (`0x386450`, `BattleMenuExec`). The B20 text said "skill menu"; that was wrong (the grep missed calls that wrap across lines).
- **Normal route (V, code; the screen was not run):** actor picks the **Item command (command-ability id 2 "アイテム") or the W-Item command (id 26 "Ｗアイテム")**: these are the only two
  command records with bit 1 set in the u16 at body+0x0b (`+0x1e` in memory) and a list mask that includes items. `StartBattleMenuSkill` (the same function opens both
  the skill list and the item list) then marks the list widget "has a special first row" (`+0xb8 = 1`, first-row id `+0xbc = -2`), and the item list opens as **menu state 3**
  with an extra first row whose id is **-2** (M's "equipment tab"; row text not looked up). Choosing that row in
  `BattleMenuItem` (touch hit at about `0x3950e8`, or the widget-kind-4 select at `0x3951b8`) calls `StartBattleMenuEquipChange(this, hand)` where `hand` is the byte at member record `+0x33`
  (not decoded; I: which hand/slot list opens first). Back/confirm inside the screen goes back to the item list through `StartBattleMenuSkill(this, true, ...)`.
- Second route (V): when `StartBattleMenuSkill` is re-opened with param_1 = true in **item mode** (state 3 branch), cursor memory is on (`GameClass+0x1a158 == 1`),
  `BattleClass+0x6e2d != 0`, and the actor's remembered row kind (`BTLACT member +0x4a8+n`) is non-zero, it jumps straight into the equipment screen
  (with the hand chosen by whether the remembered id equals the member's hand item at member `+0x4e` / `+0x50`). This is the path B20 described; it only applies to the item list.
- **`DrawBattleMenuEquipChange` `0x39684c` is never called (V):** no `bl`/`b` to it, no PLT call, no data pointer and no `adrp`+`add` to its address anywhere in the image (same for
  `DrawBattleMenuMain` `0x396754`, `DrawBattleMenuSkill` `0x39675c`, `DrawBattleMenuItem` `0x3967c4`). Drawing is done by `BattleMenuDraw` (states 4/5 draw the two windows and the widget at
  `+0x6e70 + 400` inline, which is exactly what the dead function does). Do not expect coverage there.
- Cheapest plan for M: a battle where the actor has the Item command (command 2) -> open Item -> tap the first row ("Equipment") -> `StartBattleMenuEquipChange`, state 4/5, `BattleMenuEquipChange`.
  The member needs at least one owned item that passes `MenuClass::IsEquip` for the hand to have a non-empty list (I). `IsEquipChangeAbility` is unrelated (field Ability menu only).

### 2.2 CalcMagicMpDamage (MP damage / MP restore)
Only caller `SetMagicDamage` (`0x3a1314`), which switches on magic record `+0x22` (the first byte after the two names and 15 header bytes of the magic entry):
1 = HP (`CalcMagicHpDamage`), **2 = MP (`CalcMagicMpDamage`)**, 3 = both. In the magic table of `boot_data.dat` (512 entries) the entries with effect 2 are (V):
**37 Aspir (black magic, row 2 bit 5, 3000 gil), 129 Aspir Samba, 144 Aspir Slash, 217 Mystery Waltz, 354 Aspir Beak, 297 "Sexy Book" (item effect), 301 Ether, 302 Dry Ether.**
Items use their effect magic through the same code: item body bytes 9..10 (BE) = magic id (Potion 420 -> 298, Ether 423 -> 301, Dry Ether 424 -> 302; V from the item table).
**So the easy trigger is using an Ether (item 423) or Dry Ether (424) on a member in battle (item command, target a party member with MP below max)** (I: that battle item use
goes through `SetMagicDamage`: `BattleMenuItem` -> `SetCommand` -> same effect pipeline; the field menu uses `MenuClass::ItemEffect` instead, which is why using Ether in the
menu never reached it). For the offensive form, give the actor magic id 37: set bit 37 of the member's learned magic (record+0x54 |= 0x20, SAVES.md B20.b) and select
Black Magic (command 7) in battle against an enemy that has MP (not all enemies do: the damage is 0/miss for MP 0).

### 2.3 CalcNormalMagicAttackDmg (enemy "normal" magic attack) - see "B21" below for the real triggers
Only caller `SetNormalMagicAttack` (`0x39fd44`), only caller `SetTargetNormalMagicAttack` (`0x39ff5c`), called by `BattleScriptExec` (`0x38c4ec`) opcode `0x6e` sub-commands 1 and 2
(sub-command 0 is the physical attack, 3 the "magic attack by id", 4 steal/drop-like, 5 gil/item reward). B20 guessed "casters in monster scripts"; B21 decoded the script
data: no enemy's own AI script contains sub 1/2. The scripts that do are **magic/ability scripts** (category 1 of `bsc.dat`), reached when a magic whose record `+0x36` script id
is one of 50, 110, 114, 121, 165, 169, 176, 450 is cast (by a party member or by an enemy). Details, formation ids and the player-side fixture are in section B21.5.

### 2.4 MenuClass::UseItem (field item menu)
- The Potion path M used goes **ItemFunc (`0x3fe0c0`) state 0 (pick item) -> state 5 (pick member) -> `MenuClass::ItemEffect`** (V: the confirm in state 5 calls `ItemEffect`
  directly). `UseItem` (`0x403e0c`) is a **second, duplicate "start using this item" routine** (same checks as state 0: item event id `item+0x1a` through `FieldClass::CallItemEvent`,
  `item+0x20` bit 5, then target-member select for item kinds < 9 or the memory list for kind 0x11) and its **only caller is `ItemFunc` state 0xd** after a dialog result 100
  (V). Nothing in the code stores 0xd into `MenuClass+0x40` by a literal (V: grep of all functions), so state 0xd is entered through a computed store or from outside the item menu;
  OPEN. Practical consequence: **`UseItem` is dead/rare code; not reachable by item use in the normal item screen.** Items that take the *other* branches in the same state-0 code
  (item event id non-zero, item with `+0x20` bit 5 "use by event", kind 0x11 "memory") are what exercise the state-0 twin of this code; candidates: Tent 435 (event item),
  Sacred Candle 433, Secret Memory 440 (kind 0x11, I).

## B21. Entering another scenario, normal magic attacks, equip-change path (answers for worker M, 12-07)

V = read in code or decoded from the extracted pack, I = inferred. Addresses are image offsets. Companion tools: `evdump.py` (maps/events), SAVES.md B18/B20 (slot layout).

### B21.1 What a scenario consists of (which files load, and when)

Scenario id n = 0..15 (`boot_data.dat` scenario table, 16 rows: SAVES.md B20.a). Per-scenario data is read from four places (V):

| Data | File | Loaded by | Keyed by |
|---|---|---|---|
| map index (map id -> pack file, offset, size) | `mpkh<n>.dat` | `GameClass::LoadStoryGameData` `0x3dfa2c` and `LoadMapHeader` `0x3e0710`, via `InitMapDataInfo` `0x3f22a4` | `GameClass+0x19fe0` at that moment |
| map blobs (tiles, events, header) | `mpk<n>_<g>.dat` | lazily, per map, in `GameClass::ReadBuffPackAndHeaderMap` `0x3f2864` (looks the map id up in the loaded index; opens `mpk%d_%d.dat` with the **live** `+0x19fe0`) | map id |
| story/map text | `msg<n>.dat` | `GameClass::ReadStoryMessageData` `0x3e07d4` (called by `LoadStoryGameData`) | `+0x19fe0` |
| formations (which enemies, positions, formation script id) | **`form.bin`**: u32 LE count (16), then u32 LE section offsets at +4+4n; each section = u16 BE offset per formation id (0 = unused), then the formation record | `BattleClass::LoadFormation` `0x3aba3c`, **every battle**, section chosen with the live `+0x19fe0` | scenario, formation id |

Scenario-independent: `boot_data.dat` (scenario table, magic, items, jobs, command abilities, **enemy records**), `bsc.dat` (battle scripts, indexed by enemy id / magic id), `mon<enemyId>_<k>.dat` (enemy graphics), `field_constant.dat`.
Files present in the pack: `mpkh` 0-12, 14, 15 (**no scenario 13**: `LoadStoryGameData` returns 0 and nothing switches; 13 is the "dummy" row), `msg` 0-15, `form.bin` has sections for all 16 (13 and 14 hold only formation 0).
Maps: scenario 14 has no map 0 (its start map is 1); scenario 15 has 10 maps (0, 200, 201, 205, 300, 400, 500, 804, 2500, 10000). The start map of every other scenario is 0 (V, scenario table block +0x0c; the title scene starts there).

Formation record (V, `LoadFormation`): u8 flag (non-zero clears `BattleClass+0x6e35`), s16 BE script id (`BattleClass+0x8bc0`, 0 = none), u8 enemy count, then count x (s16 enemy id, s16 x, s16 y, u8 flag), then optional u8 count + (u8 slot, u8, s16) rows (party slot overrides). Formation 0 of every scenario is the party layout (enemy id 0 = party slot). **The same formation id means different enemies in different scenarios** (for example scenario 5 formation 200 = enemy 237, scenario 6 formation 120 = enemies 294 + 295); M saw identical monsters in every scenario because `+0x19fe0` was 0 at battle time (see B21.2).

### B21.2 The scenario variables and who reads them

| Name | Address | Meaning |
|---|---|---|
| current scenario, "var5[0]" | `GameClass+0x19fe0` | read by `LoadStoryGameData`, `ReadBuffPackAndHeaderMap`, `ReadStoryMessageData`, `LoadFormation`, `SaveGameData` (slot+0x13), `SaveSuspendData`, title/story UI |
| loaded scenario | `GameClass+0x19fe8` | set by `LoadStoryGameData` after a successful load; zeroed by `LoadScenarioData` |
| **target scenario, "var5[3]"** | **`FieldClass+0xe464` = `GameClass+0x43534`** | **the one the map loader compares** |
| max scenario reached | `GameClass+0x19fe4` | slot+0x14; `LoadMap`/`LoadData` raise it to max(0x19fe0, 0x19fe8, itself) |
| group register | `FieldClass+0xe470`, `+0xe474` | set from the scenario table row (`+0x1a050[n]`) by `LoadStoryGameData` |

The scene scripts reach them as variable type 5: index 0 -> `+0x19fe0`, index 3 -> `+0xe464` (`SetVariable` `0x3cc524`, `GetVariable` `0x3cc3bc`, `MoveScript` `0x3d292c`). **Index 1 has no case (write is ignored).**

**The scenario switch is in the map loader, not in the variable write (V).** `FieldClass::LoadMap` (`0x3b1bd4`) and `FieldClass::LoadData` (`0x3b1060`, the flag/variable loader of a save slot) both begin with:
if `FieldClass+0xe464 != GameClass+0x19fe8` then log "MoveScenario", copy `+0xe464` into `+0x19fe0` and call `LoadStoryGameData()`. (`LoadMap` additionally does nothing at all unless the map id is
in `0..9999`; common events 10000+ are part of every pack.) After that `LoadMap` raises `+0x19fe4` and calls `ReadBuffPackAndHeaderMap(mapId)`; if the id is not in the loaded `mpkh` it returns NULL, `LoadMap` returns false **without creating the event tables**, and the next
`FieldClass::UpdateEventAppear` (`0x3d10a8`, which walks `FieldClass+0xf3e0`) dereferences null: this is M's crash for maps that only exist in other scenarios.

**Why M's attempt kept scenario 0:** M wrote `+0x19fe0 = n` and called `LoadStoryGameData` (so `+0x19fe8 = n`), but `FieldClass+0xe464` (var5[3]) was still 0. The next `LoadMap` saw `0 != n`, copied 0 back into `+0x19fe0`, and reloaded scenario 0. From then on formations, text and maps were scenario 0 again.

**What a script does** (V, scenario 0 map 2901 ev 0): `var5[0] = 2`, `var5[1] = 2` (ignored), `var5[3] = 2`, then the common event 260 (go to map): its `MAP_CHANGE` -> `SetMapChange` -> `LoadMap` -> switch. A save slot does it in `GameClass::GetGameData` (`0x3f149c`): it copies **slot+0x13 into `FieldClass+0xe464`** (not into `+0x19fe0`) and slot+0x14 into `+0x19fe4`, and later calls `FieldClass::LoadData(slot, 0x2c2a)`, whose first statement is the switch above. So **`+0x19fe0` is only ever set indirectly**; `SaveGameData` writes it back to slot+0x13.

### B21.3 Does `SetMapChange` skip the load? No (V)

`FieldClass::SetMapChange` (`0x3afde4`) only stores the request (`FieldClass+0xc50` map, `+0xc54` layer, `+0xc58` x, `+0xc5c` y, `+0xc60` dir, `+0xc64` reload flag), asks for the map-change mode (`GameClass::ModeCheck/ModeChange(3)` or `SetWipe(3,0,3)` when the last argument is true) and records next mode = `type + 0x10000` (`+0xc20`). The load happens later in `FieldClass::ModeInit` (`0x3b2d10`), which calls `LoadMap(map, layer, x, y, dir, reload)`. The first argument `type` picks what is reset before `LoadMap`:

| type | wrapper | `ModeInit` resets first (all six groups) | used by |
|---|---|---|---|
| 0 | `SetMapChangeSelect` `0x3b1994` (also `0x3afd10` with layer -1) | `InitFlagAndVariableOfSelect` `0x3c3f90`: **flag type 2, variable types 2 and 3** (NOT flag type 0 / variable type 0) | the script opcode MAP_CHANGE (0x41) |
| 1 | `SetMapChangeLoad` `0x3b19d0` (also `0x3afd90`) | `InitFlagAndVariableOfLoad` `0x3c40b4`: **flag type 0, variable types 0 and 2** | loading a save |
| 2 | `SetMapChangeContinue` `0x3b1a0c` (reload = true) | `InitFlagAndVariableOfContinue` `0x3c41d8`: flag 0, variable 0 and 2; then adds the "resume" trigger | resume suspend save |
| 3 | `SetMapChangeReload` `0x3b1a48` (reload = true) | `InitFlagAndVariableOfReload` `0x3c42fc`: variable type 2 only | reload current map |

M's call `SetMapChange(field, 0, map, -1, x, y, dir, false, false)` is exactly the script MAP_CHANGE (type 0). So it does not skip the scenario check; it fails only because var5[3] was not set.

### B21.4 Minimal correct ways to start in scenario N

**A. Save edit (preferred for a NORMAL slot; CORRECTED by M, see B21.9 item 1: do not use it on the suspend slot).** Edit a slot (SAVES.md layout) so that:
1. **slot+0x13 = N** (this becomes var5[3] on load and triggers the pack switch, with `LoadStoryGameData` running *before* the slot's flags are read, so the saved flags survive);
2. slot+0x14 (max scenario) >= N (cosmetic: `LoadMap` raises it anyway); slot+0x15 bit (N & 0x1f) is only a "saved in this chapter" mark (optional);
3. the map id at slot+0x2bfa **exists in `mpkh<N>`**: use the start map (0 for N = 0..12 and 15; 1 for N = 14; N = 13 is unusable). Maps per scenario: `evdump.load_scn(N)`; the slot stores no x/y, `LoadMap` with layer -1 uses the map's own start position;
4. the banked story flags (flag types 1, 3, 4; variables 1, 4) go in the group bank of N (SAVES.md B20.a: N = 0, 1 -> group 0; 2, 4, 6, 8 -> 1; 3, 5, 7, 9 -> 2; 10 -> 3; 11-15 -> 4). Flag type 2 and variable type 3 are cleared by `LoadStoryGameData` at game start only if the loaded scenario changes during the load, i.e. before the slot data is read, so the saved ones stay.
No save has needed any other field for the pack switch.

**B. Test shortcut in a running session (no save), in this order (V for each step, nothing run):**
1. Write **var5[3] = N** (`GameClass+0x43534`, i.e. `FieldClass+0xe464`). Also write `GameClass+0x19fe0 = N` if you like (harmless: it is overwritten from var5[3] by the switch). **Do not call `LoadStoryGameData` yourself** unless var5[3] already equals N; if you do, remember it clears flag type 2, variable types 2 and 3 and flag type 1 index 0 of every group, resets the group register and re-reads `msg<N>.dat`.
2. Call **`FieldClass::SetMapChangeLoad` (`0x3b19d0`; `this` = `GameClass+0x350d0`, args map, layer = -1, x, y, dir)** with a map id that exists in scenario N. Prefer type 1 over M's type 0: it also zeroes flag type 0 / variable type 0 (which is what makes a map's first auto event start; see B21.5). Type 0 works for the switch but leaves flag0 untouched.
3. After the map is up (the first `LoadMap` has switched the scenario), set any flag type 2 / variable type 3 values you need; set banked flags either before step 2 (they are not touched by the switch except flag1[0], which `LoadStoryGameData` clears in each group) or after.
4. Battle formations now read section N of `form.bin` (B21.1). Check `GameClass+0x19fe8 == N` and `FieldClass+0xdc10 == mapId` before starting battles.

### B21.5 Why map 2901's auto event did not start (V mechanism, I for M's state)

Scenario 0 map 2901 ev 0 is `boot = auto` with appear condition **`flag0[0] == 0`** (`evdump.py 0 2901`). Flag type 0 is the per-map scratch flag array. `flag0[0]` is "map entry setup has run":
- common event 261 (map 10000; parallel, appears when `flag0[0] == 0`) sets `flag0[0]` on its first line and does the arrival setup;
- common event 263 clears `flag0[0]` (and flag0 8, 10, 11, 12, 13, 2, 27, 14, 4, 26, variables var0[15], var0[16]);
- common event 260 (the script "go to map" helper; MAP_CHANGE is its last line) calls 263 right before the `MAP_CHANGE`, so on arrival `flag0[0]` is 0 and the map's auto events are started on the first tick (they are checked in event-index order, map events before common events, so ev 0 is tested before 261 sets the flag; I).
A direct `SetMapChange` type 0 skips ev 260/263 and `InitFlagAndVariableOfSelect` does not touch flag type 0, so **`flag0[0]` is still 1 from the previous map** (261 set it there) and 2901's ev 0 can never start. Fixes (any one): use type 1 (`SetMapChangeLoad`), which zeroes flag type 0; or clear `flag0[0]` (flag type 0 index 0, word 0 bit 0 of the type-0 array; it is not saved) just before the map change; or call common event 260 the way scripts do (registers var2[0..8] = map, layer, x, y, dir, SE, 0, 0, fade). A **save placed on map 2901** also works, because loading zeroes flag type 0 and the auto event starts on arrival. If it still does not start, check map flag 0x2000 (`FieldClass+0xdc35`, blocks all events) and that the previous event stack is empty. (M's actual `flag0[0]` value was not seen; verify it with a log of flag type 0.)

### B21.6 Who fires `SetNormalMagicAttack` / `CalcNormalMagicAttackDmg` (answers 2)

Chain (V): `BattleScriptExec` (`0x38c4ec`) opcode **0x6e** (format below) with sub-command 1 or 2 -> `SetTargetNormalMagicAttack` `0x39ff5c` -> `SetNormalMagicAttack` `0x39fd44` -> `CalcNormalMagicAttackDmg`.
`bsc.dat` (V): u32 LE count 2, u32 LE offsets (+4, +8): **category 0 = one script block per enemy id (1025 blocks, indexed by enemy id)**, **category 1 = one block per magic script id** (`GameClass::GetMgcData(id)+0x36`, the BE16 at magic body offset 28; also command-ability scripts use category 1 with index `command body +0x14 (BE16) - 1`). Inside a category: u32 BE offsets per index (relative to the category start); a block starts with four BE16 "kind" offsets (0 start-of-battle, 1 counter, 2 unused, 3 on-death; -1 = none), the **action/main script is at block+8**. Enemy ids = the first value of each formation row = `BTLACT+0x18` (V, `SetBtlEnemyParam` `0x39b1ac`). The interpreter loops opcode bytes; I decoded the length of every opcode that occurs (a full walk of all 2050 blocks, following both sides of every IF/jump, ended without an unknown opcode: so the length table is right for this data).
Opcode 0x6e layout: `6e sub a b mode power:w ...`; sub 0 = 11 bytes (physical), **sub 1 and 2 = 14 bytes (normal magic; word at +5 = power %, word at +8 = parameter)**, sub 3 = 9 (cast magic by id), sub 4 = 15, sub 5 = 9.

**Result 1: no enemy's own AI script uses sub 1 or 2 (V).** (My first byte-scan found hits in enemy blocks 51, 195, 237, 559, 575; all were operand bytes of other opcodes, not instructions.)

**Result 2: only 8 magic-script blocks contain it (V, by the walk):** script ids 50, 110, 114, 121, 165, 169, 176, 450. They run when the magic with that script id is cast, by either side:

| Script id | Magic id and name (Japanese; gloss I) | Reachability of the 0x6e | Party can cast it from (command id) |
|---|---|---|---|
| **50** | 50 チョコボ (Chocobo summon) | **unconditional** (straight-line script: message, target, animation, 6e sub 1 power 100) | 9 Summon, 42 All skills (category 3) |
| **114** | 113 真空波 (Vacuum Wave, halves HP) | **unconditional**, followed by a sub 4 | 15 Fist skills, 42 (category 9) |
| 110 | 110 はっけい (random status) | after an IF | 15, 42 (category 9) |
| 121 | 122 レクイエム (Requiem; two uses: sub 2 then sub 1) | inside IFs | 16 Sing, 42 (category 10) |
| 165 | 165 ハートを盗む (Steal Heart) | after IFs | 5 F-ability (category 16) |
| 169 | 168 号令 (Rally) | after an IF | 5 (category 16) |
| 176 | 175 かすみ二段 (Kasumi double) | after an IF | 5 (category 16) |
| 450 | 450 はっけい (second entry, no description) | inside IFs | 24 Blue magic (category 17) |

**Party-side fixture (I, simplest): learn magic 50 or 113 and cast it.** Set the magic bit in the member (record +0x50 + id/8, bit id%8: SAVES.md B20.b; `MakeListToCommand` `0x3e24a8` lists magics whose category byte (magic body +0) is in the command's list mask and that are learned by the member or globally), and give the member the command (9 for 50, 15 for 113). Use an ordinary battle.

**Enemy-side fixture (V decode, I for the AI branch conditions):** only **enemies 294 and 297** choose magic 450 (`bsc` category 0 blocks 294, 297: a random-choice opcode 0x65 with four weighted actions {action type 0 id 1, type 1 magic 452, type 1 magic 83, type 1 magic **450**}, weights 10 each, in a branch guarded by IFs on battle variables: evaluated in B21.9 item 2). Both exist only in **scenario 6**:
- **formation 120 = enemies 294 + 295** (positions (192,140), (48,140)): started by **scenario 6 map 1125 ev 11** (cell (8,15), `range_in_always`, no appear condition, straight-line cutscene then `VAR_LIST [0]=120 ...; CALL ev 257` = battle).
- **formation 123 = enemies 297 + 298**: started by **scenario 6 map 1125 ev 14** (cell (0,6), `auto`, appear `flag2[2] == 1`; the script runs a cutscene, `RECOVER`, then `[0]=123; CALL 257`).
No formation of scenario 0 (or of any other scenario) includes enemies 294 or 297 (V from the `form.bin` walk). Needs the scenario switch of B21.4 (slot+0x13 = 6, map 1125). The enemy picks magic 450 randomly per turn once its branch is reached, so run several turns.

### B21.7 Event opcodes M has not covered: where scenario 0 runs them (V from `evdump.py --find`)

| Opcode | Scenario 0 location (map, event, cell) | Notes |
|---|---|---|
| YES_NO | map 505 ev 2 (14,17) and ev 9 (14,16); map 508 ev 2 (11,4) and ev 7 (11,3); map 2301 ev 2 (4,4) (inn, appears while `flag1[201]==0`); map 2501 ev 1 (19,9) (appears while `flag1[56]==0`); maps 2503 ev 7, 8, 11-17, 19; 2517 ev 6; 3002 ev 16 | all `select` events (confirm facing them); 505/508 are the first-town NPCs; 2301 is an inn (sets `flag1[201]`) |
| DIVERGE | map 902 ev 3 (26,14, appear `flag5[10]==0`), map 2517 ev 2 (4,5), map 2612 ev 4 | the shop events: the branch picks which stock list opens |
| GOTO_RND | **none in scenario 0**; first uses scenario 5 map 2002 ev 16 (17,0, auto, appear `flag2[41]==1`) and map 2004 ev 1 (2,0, same) | needs scenario 5 (B21.4) |
| MAGIC | maps 800-803 ev 6 (call-only, id 0x32 = 50 learned); map 2011 ev 6, 8, 9 | `MAGIC` grants a spell; map 2011 ev 6-12 are the 7 crystal events (21,10), (17,18), (14,15), (17,9), (22,7), (11,20), (18,22), each appears while `flag1[101..107]==0` |
| JOB_CONTROL | map 2011 ev 6-12 (same seven crystals) | one job per crystal |
| HP, MP | MP: map 800 ev 3 and map 802 ev 3 (area 12x10 at (14,10), `select`, MP restore 999); HP and MP also in common event 265 (map 10000) | ev 265 is a debug-style menu event (`boot=auto`, appears while `flag0[3]==1`; not reachable normally) |
| PARTY_EDIT | only common event 265 line 31 | same debug event, so effectively only via `flag0[3]` |
| WORLD_MAP | common events 265 line 116 and 280 line 11 | ev 280 (parallel) needs `flag0[52]==1` plus item 418 in the bag and `event(125,0,4)==1`, I |
| SAVE | **none in scenario 0**; scenario 2 map 1201 ev 0 line 13, scenario 3 map 1401 ev 0, scenario 4 map 1201 ev 0, scenario 6 map 1301 ev 0 | all are `auto` events on arrival (appear `flag0[0]==0`), so entering those maps (B21.4) fires SAVE |

### B21.8 Open (status after M's round 3 in B21.9)

- `flag0[0]` value in M's failed 2901 run was not observed; B21.5 is the code-level reason.
- Conditions guarding the 0x6e sub 1/2 in scripts 110, 121, 165, 169, 176, 450 and the branch that reaches magic 450 in enemies 294/297 were not evaluated.
- Member record `+0x33` (the hand argument of the equip-change screen), the row text of the id -2 item-list row, and the exact order of event evaluation (map events before common events) are inferred, not read.
- Opcodes with no scenario-0 sample: GOTO_RND and SAVE (see the table); M needs scenarios 5 and 2/3/4/6.

### B21.9 M's in-game results (round 3; both the recompiled and the original library), answered in B22 (12-07)

Legend: CONFIRMED / CORRECTED = M's run; the code reading behind each is V (read) or I (inferred).

**Confirmed by M:** scenario switch = var5[3] (`GameClass+0x43534`) + `SetMapChangeLoad` `0x3b19d0` type 1; formation ids are per scenario; a suspend save the game wrote inside a scenario resumes there (slot+0x13 = 5); a type-1 entry fires auto/arrival events; Chocobo (magic 50, Summon) and Vacuum Wave (113, Fist "Martial Arts") reach `SetNormalMagicAttack` / `CalcNormalMagicAttackDmg`; GOTO_RND on maps 2002/2004 needs `flag2[41]==1`; SAVE events at s2 1201, s3 1401, s4 1201, s6 1301; YES_NO and DIVERGE; the map 2011 crystals (JOB_CONTROL + MAGIC) need `flag1[114]==1`; the effects of common event 265.

**1. CORRECTED: editing slot+0x13 + map id in an EXISTING suspend save crashes on resume (SEGV at 0x4 in `LoadMap`).** Cause (V code path; the match with the fault address 0x4 is I): the Resume path is `FieldMapContinue` -> `LoadMap` `0x3b1bd4` with `reload = true`. In reload mode `LoadMap` skips `InitChara` (`0x3af570`) and `InitPlayer`, because `LoadResumeData` `0x3b179c` has already restored the 64 character records (`FieldClass+0xc68`, 200 bytes each) of the OLD map from the suspend image. After loading the new map's event list, `LoadMap` calls `InitEventData(i, true)` `0x3bbc84` for every event of the new map whose type byte (+7) is 0 (a chara event). That function scans the 64 records for one whose id (record word 0) equals the event's id (event BE16 at +0); when none matches (the new map's NPC ids are not in the old image) the record pointer stays **NULL** and it calls `LoadCharaImage(this, NULL, ...)` `0x3bc3dc`, which reads `record[1]` (the record's image index, +4): a read at address 0x4. So the suspend image carries, per scenario/map, the chara records (ids, image index, position, animation) and the 0x20-value blocks (SAVES.md section 3), and the edit leaves them describing the old map. A suspend save the game wrote inside that map is consistent by construction. Ways round it: (a) put the edit in a NORMAL slot and use Load (not Resume): reload is false, `InitChara`/`InitPlayer` rebuild everything, the player goes to the map's start tile; (b) if a Resume is needed, also rewrite the 64 records so that every chara event id of the target map has a record (ids and field set from a save written in that map); (c) pick a target map with no type-0 (chara) events. Not checked by running anything here. Verified by the orchestrator 12-07 (Capstone): `LoadCharaImage` `0x3bc3dc` loads `[x1,#4]` at `0x3bc440` and `0x3bc47c` with no null check on x1, so a NULL record faults at address 0x4, which matches M's SEGV at 0x4. Not checked: `InitEventData`'s NULL path itself.

**2. CORRECTED: enemies 294/297 casting magic 450 in scenario-6 formations 120/123 (the main lookup).** Their `bsc.dat` category-0 blocks (294: 691 bytes, 297: 644 bytes) were disassembled by hand with the validated opcode lengths; the IF/compare and value-kind semantics were read from `BattleScriptExec` `0x38c4ec` (opcode 9 types 0/1, opcode 8 = arithmetic `A = A op B`, opcode 7 = flag set, opcode 0x65 = weighted random), `BSC_GetValue` `0x3a9dc0` (kind 0 literal, 3 battle variable `BattleClass+0x87cc+4*i`, 2 battler parameter, 5 random range `lo = value>>16`, `hi = value&0xffff`, via `Rand(hi-lo+1)+lo`) and `BSC_GetParamValue` `0x3ab5e8` (jump table at file offset 0x3186cc; param 0 = `BTLACT+0x19c`, param 9 = current HP in percent). `GameClass::Rand(n)` = `rand() % n`, so 0..n-1.
- `BTLACT+0x19c` is **the number of times this enemy's main action script has been started** (incremented in `StartBattleScript` `0x38b578` for category 0, script kind 4, before the script runs; reset by `BTLACT::Init`). The first action sees 1.
- **Enemy 294** main script (block+8): `var[0x20] = Rand(101)` (0..100), then
  - if action count == 5: a fixed 417-byte story sequence (casts 449, ... , ends with 452) and END; (I: a one-off phase)
  - else if `var[0x20] <= 60` (probability 61/101): target pick (50% random), then weighted random of magic 272, 273, 274 (20 each): **no 450**;
  - else (`var[0x20] > 60`, 40/101 = 39.6%): `RND` of {attack (action type 0, id 1), magic 452, magic 83, magic **450**}, weights 10 each. Pick = `Rand(40)`, subtract 10 per entry until < 1, so 450 needs `Rand(40)` in **31..39** (9/40 = 22.5%, not 25%).
  - Total per non-fifth action: 40/101 x 9/40 = **8.9%** to cast 450.
- **Enemy 297** (formation 123): same `var[0x20]` roll (on action 2 it also sets battle flag (2,0x23)). Then: if battle flag (2,0x20) is set (phase 2) it jumps to a second pool (magic 439/431/412, 421, 164, attack, 449 under other `var[0x20]` splits), **no 450**. If the flag is clear and HP% < 50: the transform sequence (raises three parameters, sets flag (2,0x20)) and END. If the flag is clear and **HP% >= 50**: the same `var[0x20] <= 60` split as 294, and 450 in the `> 60` branch with the same 9/40. So 297 casts 450 only in phase 1 with HP >= 50%.
- When 450 is picked, magic script 450 (category 1, block 450, one script) runs: `var[0] = Rand(101)`; **`var[0] <= 20` (21/101) -> opcode 0x6e sub 1 (the normal magic attack)**; 21..40 -> cast magic id 29; 41..60 -> id 229; otherwise a coin flip between id 4 and id 44. So the chance that an enemy-294 action reaches `CalcNormalMagicAttackDmg` is 8.9% x 20.8% = **about 1.85% per action (~1 in 54 actions)**, which is why 7k-12k frames at LV99 (the party kills 294 within a few turns) never showed it.
- **Fixture to force it:** keep the enemy alive and acting and the party alive (do not kill it: attack with a weak member or only defend, set the party's HP high), keep 297 above 50% HP, and either (a) wait: expect ~54 actions of 294; or (b) force `GameClass::Rand` (`0x3ec754`) at the three consecutive calls in 294's action: result >= 61 for `Rand(101)`, then `Rand(40)` in 31..39, then inside script 450 `Rand(101)` <= 20 (other random calls in between, such as target pick, are not on this path: the `> 60` branch has none). Or (c) edit the enemy-side values: no state variable can be set from outside, since `var[0x20]` is rewritten at the start of every action. Do not rely on the 5th action (that is the story sequence).

**3. CORRECTED: SAVE events cannot be reached by resume or save edit.** The SAVE sits in the map's arrival (auto) event, which keeps the field busy, so (M's observation; I as to why) the once-per-map-entry suspend save from `MoveMainProcess` (SAVES.md section 1) is not written before the player can quit, and an edited suspend save fails as in item 1. They do fire on a `--map` (type-1 `SetMapChangeLoad`) entry. Use `--map` for 1201/1401/1301.

**4. CORRECTED: common event 265 needs `flag0[3]==1` AND one of `flag0[20..25]`** (not only `flag0[3]` as B21.7 said for the debug menu rows; B21.7 shows the appear condition of the event header only).

**5. Maps 800/802 event 3 (MP restore) never triggered from any neighbouring tile (I, from `SelectedEvent` `0x3b892c` and `GetAppearEventDataOfPosition` `0x3cfaa4`):** event 3 is a **type-0 (chara) event**, `boot = select`, header (14,10) size 12x10, no appear condition. For chara events the select hit-test **ignores the 12x10 rectangle**: it takes the tile in front of the player (skipping over a counter-attributed tile, flag bit 5), asks `GetAppearEventDataOfPosition` for an event, and for a type-0 event uses the **chara record's CURRENT tile (`GetAfterPosition` of the chara with that id), size 1x1, and its layer** (high nibble). So the test must face the NPC's actual tile, not the header rectangle; the start tile is (14,10) (I: header x,y of a chara event) but the NPC may have moved or sit on another layer; read `FieldClass+0xc68` records (record word 0 = id 3) for the real x/y/layer. Line 0 of the script is `IF GetSceneEffectActive == 8 then EXIT` (`etc(0,4,4)`), so a running screen effect of kind 8 would swallow the event (V: `GetReferenceEtc` `0x3cf0d8` type 4 index 4). Events 2 and 4 of the same maps are chara events too (overlapping header rectangles are not hit areas).

**6. Entry direction (M):** 2501 ev 1 (19,9) and 902 ev 3 (26,14) are entered from above (stand at y-1, facing down). These are select events whose hit tile is the tile in front, so the header y is the row below the player.

**7. Crashes in the ORIGINAL library too (same fault addresses), so game/data bugs, not translation bugs:**
- scenario 4 map 2: fault 0x400 in `MoveCharaAction`;
- scenario 6 map 625: fault 0x10 in `MoveScript`;
- scenario 10 formation 176: fault 0x0 in `BattleScriptExec`;
- the exit of scenario 4 map 2011 leads to scenario 4 map 2, which crashes the same way. (Not analysed further; the recompiled build matches the original here.)

Status of B21.8: `flag0[0]` still unobserved; the guard conditions of 450 are now evaluated (item 2); scripts 110, 121, 165, 169, 176 not evaluated; member `+0x33` still open; GOTO_RND and SAVE now seen by M (items above).

## B27. ActionChainExprosion and EneActionSwap: who starts them (12-07, for worker M)

> Orchestrator check 12-07 (static, with `tools/datafiles/ffddump.py` on the extracted pack): magic body[27] counts over all 512 magics = 0:500, 1:2, 3:5, 4:2, 6:1, 7:1, 10:1 (magic 323 only), 11:none; magic 323 body[27] sits at boot_data.dat file offset 29937 (value 10). **V.** Runtime items (self-destruct, swap and chain patches) are with worker M.

Legend: V = read from code/data this session; I = inferred, needs a run.

### B27.1 The action kinds and their entry points (V)

`ChrActionExec` `0x38f...` (switch at the `case 0x1d` / `0x20` / `0x21` arms) dispatches the queue entry's action kind (`BTLACT + 0x508 + 0x20*queueIdx`):
kind `0x1d` -> `EneActionSwap` `0x3a8c2c`; kind `0x20` -> `ActionMyExprosion` `0x3a9000`; kind `0x21` -> `ActionChainExprosion` `0x3a91b4`.
Kinds are queued by `SetStartAction` `0x39ccbc` / `SetPlayAction` `0x39bb04` (queue write of the kind), with these callers (V, all call sites with a constant or table value checked):

| kind | who queues it | data that must say so |
|---|---|---|
| `0x1d` swap | **only** `BattleScriptExec` `0x38c4ec` `case 0x3c` (bsc opcode **0x3c**, 1 byte, no operands): `SetStartAction(current bsc character, 0x1d)` | an `0x3c` byte in a `bsc.dat` script |
| `0x20` self-explosion | `ChrActionMagicUse` `0x3a6a34`: magic record `+0x34` (u16; file body byte **27**) == 10 -> `SetPlayAction(0x20)` | magic with body[27] = 10 |
| `0x21` chain explosion | (a) `ChrActionMagicUse`: magic `+0x34 == 0xb` (body[27] = 11) -> `SetPlayAction(0x21)`; (b) `ActionChainExprosion` itself, state 1: `SetStartAction/SetPlayAction(0x21)` on every OTHER living battler of the same side (`BTLACT+0x14`) | magic with body[27] = 11 to start a chain |

Other sources of an arbitrary kind: command abilities (`BSC_SetAction` `0x3a967c` and `ChrActionStart` `0x3a4d70` use command record `+0x26` = file body byte **19** as the kind) and `EneActionStart` `0x3a7c40` (replays `BattleClass+0x81c4`, which is that same command byte, or 1 / 2). Magic record layout used: file body byte k of `LoadMagicData` `0x3de088` (b27 = record `+0x34`, b28..29 = script id at `+0x36`); command record `+0x24` = body 17..18, `+0x26` = body 19, `+0x28` = body 20..21 (script id + 1, as acts.py in B21).

### B27.2 What the shipped data contains (V, walked all 840 non-empty bsc.dat blocks with no decode error, and all 512 magic and 50 command bodies)

- **Swap (`0x3c`): zero occurrences** in any `bsc.dat` script (opcode histogram of every reachable instruction: 0x3d appears 7 times, 0x3c never). Command bodies use kinds 0..4 only (22/3/23/1/1 commands). So `EneActionSwap` is **dead code in this game's data**: no enemy, magic or ability can reach it.
- **Magic body[27] values**: 0 (500 magics), 1 (2), 3 (5), 4 (2), 6 (1), 7 (1), **10 (1: magic 323 "jibaku", Self-destruct; script id 323)**, and **11 (none)**. So `ActionMyExprosion` (kind 0x20) is real and reachable through magic 323; **`ActionChainExprosion` (kind 0x21) has no starter in the data** (magic 323 plays kind 0x20 only, and ActionMyExprosion never queues 0x21). It is also dead code in the shipped data.
- Reading of the chain code (V): state 0 plays kind 0x20 on the caster; state 1 copies each other same-side battler and queues kind 0x21 on it (enemy side: slots 5..12, party side: slots 0..ActivePartyCount-1); so a chain makes a whole side explode one after another; a final state 100 clears the "dead" marks.

### B27.3 Who uses magic 323 (the kind-0x20 path M can reach today)

Action type 1 (magic) id 323 appears in the bsc action list of enemies **33, 75, 98, 192, 246, 380, 540** (enemy 0 is the party slot, not an enemy). Enemy -> AI script: **the enemy id is the index of the `bsc.dat` category-0 block** (this is how B21/B22 found 294/297; there is no separate AI-script-id field in the monster body, the monster body does not need one; I for "no field": the 64-byte body was not decoded byte by byte, but `StartBattleScript` takes the block index from `BTLACT+0x18`/`+0x1c0` which are filled from the formation entry's enemy id). Script start offsets: header words 0..3 (s16 at block+2k, script at 2k+word; -1 = none) plus the main script at block+8; start kinds (`StartBattleScript`): 4 = main action script (block+8), 1 = counter script (`CheckCounter` `0x38ed3c`, after the enemy was hit by the other side), 0/3/100 others.

| enemy | script that casts 323 | guard (my disassembly; polarity per B22: true falls through) | formations (scenario: id) |
|---|---|---|---|
| 33 | main (block+8) | `IF param9 >= 20` then magic 323 else attack | s0: 96, 105, 106, 172, 204, 212, 217; s3: 123, 133 |
| 192 | main | `IF param9 > 20` then (`0a 02`) 323 else attack | s4: 142, 143, 145 |
| 246 | main | `IF param0 != 3` then 323 else attack; also script kind 1 (counter): conditions on a flag, then 323 | s5: 137, 139, 146 |
| 75 | counter (word1 -> block+15) | needs `var[0x20]` roll, `param9 >= 50` style checks then a flag test, then 323 | s1/s2: 31, 35, 36, 37, 39, 41, 44, 49 |
| 98 | counter | two branches: one casts 323, the other magic 27 | s1/s2: 100, 101, 102, 114 |
| 380 | counter (word1) | `param13 == 22` ... then sets variables and casts 323 | s8: 10, 14, 15, 17, 18; s9: 88..92 |
| 540 | counter | `flag(2,0x...)`, `param9 >= 70` then 323 | s6: 272; s11: 87, 89, 90, 91, 94 |

(I: what param 0 / param 9 / param 13 mean beyond B22's "param0 = script start count (first action sees 1), param9 = HP percent". The polarity of `IF` is V from `BattleScriptExec` case 9 type 1: op 0 `!=`, 1 `==`, 2 `>=`, 3 `>`, 4 `<=`, 5 `<`, true falls through. The odd result that enemy 33 casts self-destruct while HP >= 20% suggests param 9 may be something else than HP percent: run it and look.)

Easiest real trigger of kind 0x20 (not 0x21): scenario 0 (the opening game), a battle against enemy 33 (formations s0:172 or s0:217 = two enemy-33; s0:106 = three). Its main script has no random guard: its first action should be the self-destruct if the `param9 >= 20` guard is true (no `--force-rand` needed). Verify with a battle log of the first enemy action.

### B27.4 Fixtures for the two dead kinds (patch the data; both I until run)

Neither kind is reachable with the shipped data, so a test must patch a file (recompiled build reads `orig/obb`; patch a copy in the test data dir, never the original). Both are single-byte edits.

1. **Swap (kind 0x1d):** in `bsc.dat`, enemy 33's block starts at file offset 5322 (`16 + offs[33]`). At block offset 25 (file offset **5347**) the bytes are `64 01 01 43 0d` (action type 1 = magic, id 323; then opcode 0x0d). Replace the 5 bytes by `3c 0d 0d 0d 0d` (0x3c = swap, rest the same wait opcode, which is 1 byte long). Then use formation s0:172. Expected: `BattleScriptExec` case 0x3c queues kind 0x1d on enemy 33 -> `EneActionSwap` runs (it flips the visible flag `+0x8e` of every battler of the same side and then a state-100 pass flips the dead/alive marks). I: what the wait opcode 0x0d does here was not decoded; if the script hangs, put `ff` after the 0x3c instead (`3c ff 00 00 00`).
2. **Chain explosion (kind 0x21):** in `boot_data.dat` the magic 323 body starts at file offset 29910; byte 27 is at offset **29937** (value 10). Change 10 to **11**. Then enemy 33 casts 323 via the chain-start path: `ChrActionMagicUse` queues kind 0x21 -> `ActionChainExprosion`. Needs at least two same-side battlers so that the spread loop runs: formation s0:172 (33 + 33) or s0:106 (33 x3). Expected: the other enemy-33 units get kind 0x21 in turn.
3. `--force-rand` is **not needed** for any of the above (enemy 33's script has no Rand call before the cast; `--force-rand FRAME:MAXSEQ` only forces the 450-magic sequence of enemies 294/297 anyway, see game.h). If the guard turns out false in the run, the fallback is attack only; then try enemy 192 (s4:142) whose `param9 > 20` guard is the same kind.
4. If M wants to avoid editing files: a debug hook that calls `SetStartAction(this, btlact, 0x1d, false)` / `0x21` on an enemy slot from the host after battle start reaches the same code (the kind switch needs only the BTLACT and its queue state 0).

### B27 runtime results (M, 12-08)

Method: coverage build (`make cov`) with temporary entry logging (not committed) on desktop, headless, `--fixed-clock`, scenario 0 formation 172 (two enemy 33), party fixture `world-magic`, no player input after the battle starts. Patched data lives only in copies of `main.obb` (the archive is XOR 0x14, same size, so a same-length patch works in place; the original is untouched). Bytes before patching, verified on the owner's data: `bsc.dat` offset 5347 = `64 01 01 43 0d` (as B27.4), `boot_data.dat` offset 29937 = `0a` (10). Both matched.

- **a. Self-destruct on the first action: refuted as stated, mechanism corrected.** At full HP (95/95) enemy 33's first action is a plain attack (action kind 1), not magic 323. Its script reads AI param 9 (see d) once per action and attacks while it is >= 20; magic 323 is cast only below 20 percent HP. Pinned with the HP poked before the script reads it: 19 of 95 gives param 9 = 20 and attacks, 18 of 95 gives 18 and casts 323 (kind 2 action, ChrActionMagic, magic 323 requested, "Self-Destruct" banner, the bomb flashes, party takes damage). V: no `GameClass::Rand` call sits between the script's param read and the cast decision (the only Rand on that frame is a Rand(9) logged just before the param read, identical in the attack case); Rand calls after the cast belong to the damage roll and the end of the action. So "no random guard" holds; "first action" does not.
- **a2. New, important: magic 323 never reaches `ChrActionMagicUse` or `ActionMyExprosion` (kind 0x20) with shipped data.** Both have 0 entries in the run above (cov counts 0). `ChrActionMagic` (kind 2) reaches the magic's own battle script when the magic's script id (body bytes 28-29, BE) is >= 1 (323 has script id 323), and only a script id < 1 makes it queue kind 0xb, which is what runs `ChrActionMagicUse`. The B27.1 table row "kind 0x20 via ChrActionMagicUse" is right about the code but magic 323 does not take that route; kind 0x20/0x21 are therefore dead with shipped data (the explosion you see is the magic 323 script plus normal magic damage).
- **b. Swap patch reaches `EneActionSwap`: V.** With the swap patch and enemy 33 below 20 percent HP, the script queues kind 0x1d on enemy 33 (`SetStartAction` kind 0x1d, same frame as the param read) and `EneActionSwap` runs 25 times (every second frame, f1576 to f1624). Both variants (`3c 0d 0d 0d 0d` and `3c ff 00 00 00`) behave the same, no hang in the script; afterwards the battle ends and the field map is shown (the swap flips the dead marks of the whole enemy side, so the side counts as defeated). Note the guard: the patched block is the below-20-percent branch, so the swap only runs once enemy 33 is under 20 percent (full-HP battles never see it).
- **c. Chain patch (body[27] 10 -> 11 alone): refuted, nothing changes.** It plays exactly like the unpatched data (kind 2, ChrActionMagic, no `ChrActionMagicUse`), because of a2. **With the script id of magic 323 also set to 0 (`boot_data.dat` 29938-29939 `01 43` -> `00 00`, copy only): V.** Then `ChrActionMagic` queues kind 0xb, `ChrActionMagicUse` queues kind 0x21 on enemy 33, `ActionChainExprosion` runs (state 0 plays kind 0x20 on the caster, `ActionMyExprosion` runs twice), and its second entry issues `SetStartAction` kind 0x21 on the other enemy-33 battler (a different BTLACT, same side). Control: the same script-id-0 patch with body[27] left at 10 queues kind 0x20 (`ActionMyExprosion` runs, 0x21 never), so the 0x20 path is also confirmed this way. Open: after the chain's second queue the battle stalls (the other unit's own `ActionChainExprosion` was not seen in the next 1000 frames, the action loop stops); not compared with the original library (the patched data cannot be run there), so it is unknown whether the original stalls too.
- **d. AI params (from `BSC_GetParamValue`, values read at runtime): 0 = script start count, 9 = HP percent, 13 = a monster stat byte.** Param 0 reads BTLACT+0x19c: enemy 33 reports 1, 1, 2, 2, 3 on successive starts (per battler; enemy 246 the same, 1 to 3). Param 9 = current HP times 100 divided by max HP, integer division (95/95 gives 100, 15/95 gives 15, 19/95 gives 20, 18/95 gives 18); B's doubt is answered: it IS HP percent, and the observed behaviour (attack at high HP, self-destruct at low HP) is the sensible direction; B27.3's "casts 323 while HP >= 20" had the branch backwards. Param 13 = BTLACT+0x58, copied from a monster-record byte (`SetBtlEnemyParam`; value 1 for enemy 33 Bomb, 4 for enemy 246 Grenade, both equal to monster body byte 18; I: looks like a small attribute such as level, unproven, and the guard `param13 == 22` of enemy 380 was not exercised because its script is in the counter path and our party never hit it).
- **e. Enemy 246 explodes on its first action: refuted; it explodes on its THIRD.** Scenario 5 formation 137 (three Grenades): the first two script starts per battler (param 0 = 1, 2) attack (kind 1); the third (param 0 = 3) queues a kind 2 action with magic 323 ("Self-Destruct", `ChrActionMagic` with `GetMgcData(323)`). So the guard `param0 != 3` leads to the attack, equality to the cast; the cast goes through the same kind-2 route as a2 (no `ChrActionMagicUse`).

Gen hash unchanged (`9515e3f5...`), no source change committed (temporary hooks were added to the cov generator set and reverted).
