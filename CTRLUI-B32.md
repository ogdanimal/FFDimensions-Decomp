# CTRLUI-B32: battle answers for the controller-first UI (Q30-Q46)

Worker B, 2026-12-08 (REQUESTS B32). Static reading of `analysis/decomp/libjniproxy.c` (offset = Ghidra address - 0x100000), rodata constants read from the ELF.
V = read in code, I = inferred (the closing lists say who checks). Nothing was run.

## 0. Read this first: two different "panes"

CONTROLLER-UI B1/B2 treat the slide-out box and the command list as one thing. They are two objects:

| Object | Built in | Widget | What it holds | Opens |
|---|---|---|---|---|
| **Drawer** (the 160x109 box, x 586 closed / 480 open, y 275) | `BattleSceneInit` 0x382470 | `MenuWidget` `BattleClass+0x6e38`, item `+0x6e40` (a `JobsMenuItemListControl`, id 100) | handle + AUTO + PAUSE + ESCAPE (children in the item's `+0xb0` array) | by tap/drag on the handle, `BattleMain` 0x384164 |
| **Command list** (Attack / Skill / Item / Defend / Change at (498,54) 140x220, plus the member name pill at (500,8)) | `SetBtlPlayerCommand` 0x393e9c (rebuilt per character) | array of 6 `MenuWidget`s at `+0x6e70` (stride 0x50) holding lists at `+0x6e50` (stride 0x120); entry 0 = main | the commands | **by itself**, see Q30 |

V (code below). Consequence: "open the command pane automatically when a character is ready" is already the game's behaviour. The drawer only matters for AUTO/PAUSE/ESCAPE.

## Q30. Auto-open: V (the command list already opens itself); I (drawer write)

- Command list: `BattleMain` pops the ready queue (`+0x7fe8` head, `+0x7fec` tail, pointers at `+0x7ff0`, 13 slots) whenever `+0x6e0c` is set, state `+0x6dfc` == 2 and no menu is open (`+0x6e0d` == 0), and calls `StartBattleMenu` 0x38670c (V). That sets `+0x6e0d` = 1, current character `+0x6e20`, a 4 tick delay `+0x6e30`, and the lists build in `BattleMenuExec` case 0. `BattleDraw` 0x385244 calls `BattleMenuDraw` 0x388740 when `+0x6e0c`, `+0x6e0d` are set and state is 2. Nothing in this path reads the drawer. The drawer closed at x 586 only covers y 275..384 of the right pane, below the list (y 54..274).
- If the first-tap-selects behaviour made it feel closed: the list opens with no selection (`+0xf8` unset) unless the remembered-command option (`GameClass+0x1a158 == 1`) finds the last command (`SetFirstSelectID`). See Q32.
- Drawer, if you still want it open: the tap path (`BattleMain`, result id 100/param 0) does exactly four things: `item+0x28` (x, float) = 480.0 (open) or 586.0 (closed); `child[0]+0xa8` = 10 (open) or 8 (closed); `child[0]+0x12` = 0; SE 1. Writing the first two reproduces it (V for what the game writes; I that nothing else is needed). There is no slide animation (the x is set at once). The hit rect follows `item+0x28` next frame (B28). In widescreen add `dx` to 480 as the existing `ENHANCE_PRE` hook does. The drag path additionally rebases `item+0x58`; not needed for a direct write. Do it once when the pane first needs to be open (for example at `StartBattleMenu`, or never if the three buttons are driven by keys, Q34/Q35).
- Tap capture: nothing in `BattleMain` guards against a write; it rereads `+0xa8` and the x each time. I (runtime check: write during a drag).

## Q31. Handle art: V

The handle is `child[0]` of the drawer item (`+0xb0` array index 0), a `JobsMenuButton` (id 100, style `+0xa4` = 2, local rect (2,2,54,105), no text). Its `+0xa8` is the icon id (8 closed, 10 open: the triangle flips) and doubles as the slide state. It is drawn by `JobsMenuItemListControl::Draw` 0x3f6124 (child virtual Draw), reached from `MenuWidget::Draw(+0x6e38)` at the end of `BattleDraw` (after the party and menu windows). Not by `BattleMenuDraw`. Skipping that one `MenuWidget::Draw` call hides handle, buttons, panel chrome and the auto pill (Q37); hit rects stay live because `BattleMain` calls `MenuWidget::Update` separately.

## Q32. Command list selection: V

- Main list = `*(BattleClass+0x6e50)` entry 0, widget `*(+0x6e70)` entry 0. List fields: `+0xc0` row count, `+0xc8` row array (stride 0x18: u8 enabled, i32 icon at +4, char* text at +8, i32 id at +0x10, i32 count at +0x14), **`+0xf8` selected row** (-1 none), `+0xfc` pressed row, `+0x104` last confirmed. Row ids = `BattleClass+0x6e84 + row*4` (command ids), count `+0x6e80`.
- Highlight: drawn **by the list**, not the rows. `JobsMenuListControl::Draw` 0x3f4980 draws each cell with `DrawBorderWindow` and style 2 (or `+0xf5`) when the row equals `+0xf8`. The list also has an optional game hand: `if (list+0xb1) DrawMoveCursor` (0x3e918c, hand icon at the selected cell, frame counter `+0x110`). `StartMessageSelect` 0x3c490c sets `+0xb1` = 1 and `+0xf8` = 0; the battle lists never set it (V). So the hand art can be switched on for battle by writing `+0xb1` = 1 (I, effect to check; clipped by a scissor at x-32).
- Setting a selection from the host: `JobsMenuListControl::SetFirstSelectID(list,row)` 0x3f5234 (sets `+0xf8` and scrolls) or `SetViewEnableItemID` 0x3f5344 (what swipes use).
- Confirm without touch: the lists report through the widget result fields. For the main list `BattleMenuMain` 0x39410c reads widget `+0x40` == 1 with `+0x44` == 3 and `+0x48` = row (`SetResultParam` 0x4128a4 writes them). I (host write of those three words works; GAMEPAD option b).

## Q33. Previous waiting character: V

- `BattleMenuExec` 0x3861d8 only tests `KeyTrigger(0x82)` (and only when `+0x6e34` is set and the menu state `+0x6e18` > 0, and the queue is non-empty). There is no "previous" key anywhere (checked `BattleMenuExec`, `BattleMenuMain`).
- "Next" does: `EndBattleMenu(false)`, pop the queue head, `StartBattleMenu` on it, `AddMenuQueue` of the old character (appended to the tail). The same code runs for the name pill (widget result id 7) and for a horizontal swipe over 20 px in `BattleMenuMain`. Touching another ready character's body on the field also switches to it (same function, `IsMenuQueueSetting`).
- Previous = rotate the queue n-1 times, or reorder `+0x7ff0[]` so the tail entry is the head (I, host emulation).
- Pill triangles: `JobsMenuMoveButton` (types 0/1, id -1, built in `SetBtlPlayerCommand` at x 502 and 634, y 28; icon table at 0x6fa90). Their `TouchUp` is a thunk to `MenuItem::TouchUp` 0x411f70, which sets no result. So the triangles return nothing (I: confirm the thunk target is `MenuItem::TouchUp`); only the pill (id 7) and the swipe act. `+0xd` (visible) is set per frame by `BattleMenuMain` from "queue head is usable", so the triangles hide themselves when no one else waits.

## Q34. What AUTO and ESCAPE set: V

All three drawer buttons are `JobsMenuButton`s with `+0x13` = 1 (toggle): `TouchUp` 0x3ac0dc XORs the byte `+0x12`. No flag is set elsewhere on the press. Children: [1] AUTO, [2] PAUSE, [3] ESCAPE (order from code: result param 2 = child 2 → pause state; `CheckEscape` reads child 3; text ids 0x1d7, 0x1d5, 0x1d6 are the labels in that order, I for which string is which).

- **AUTO** = byte `child[1]+0x12`. `BattleMain` copies it every tick into `BattleClass+0x6e35` and, when set, writes `GameClass+0x1c` = 2 (meaning not decoded). `SetAutoModeCommand` 0x38b70c reads `+0x6e35`.
- **ESCAPE** = byte `child[3]+0x12`. It is a **latched toggle, not a held button**: one tap leaves it on until tapped again (TouchUp XOR). No gauge is drawn (`+0x7e84` is only touched by `CheckEscape`; no draw function reads it). Mechanism, `CheckEscape` 0x385814 (called from `BattleMain` each tick; returns 1 = skip `BattleScadule` that tick): while the byte is 1 and `+0x6dfc` == 2 it sets `+0x7dec` bit 0, resets `+0x7e84`, puts the party in the wait pose; then each tick (no one acting, `IsEscapeOK` true) it increments `+0x7e84`, and at `+0x7e84 >= +0x7e88` it starts the flee (state words from 0x6f880 = 5/0 into `+0x6e04/+0x6dfc`; the real flee runs in `BattleScaduleEscape` 0x391278). Needed ticks `+0x7e88` = (`+0x7de0` * clamp(ratio, 0x40..0x200)) >> 8, computed in `InitBtlStatus` 0x399ac8. Setting the byte to 0 cancels (clears `+0x7dec` bits 0 and 1 and the "can't escape" message).
- **PAUSE** = a result, not a flag: `BattleMain` result id 100 / param 2 → `+0x6de8` = `+0x6dec` = 5, SE 10, `SoundCtrlClass::Stop(2)`.

## Q35. Host-key invocation and blocking: V for the mechanism, I for "works unchanged"

- AUTO: write `child[1]+0x12` (child array = `*(*(BattleClass+0x6e40)+0xb0)`, entries 8 bytes apart) to flip it; it is the same byte the tap flips. `BattleMenuExec` then calls `SetAutoModeCommand` for the open menu's character on the next tick (it closes the menu). Do not write `+0x6e35` alone: `BattleMain` overwrites it each tick from the child.
- ESCAPE: set `child[3]+0x12` = 1 on L+R down and 0 on release to get a hold feel; the game's own delay is `+0x7e88` ticks of continuous 1. Or toggle on a press for the original latched feel. Any state with `+0x6de8` > 1 (the byte is read in `CheckEscape` only when `+0x6dfc` == 2).
- Escape blocked: `IsEscapeOK` 0x38acb0 returns 0 when `BattleClass+0x7de8` bit 4 is set. That bit is set by the battle script flag opcode (`BSC_SetFlag` 0x3a9bb4, type 5, flag id 4 with the 0x0000 group; data, not code), so boss fights block it in their scripts. It also returns 0 when there is no usable living party member or all remaining enemies are in the 0x20400 status group. Further start guards in `CheckEscape`: `+0x7e80` > 0, `+0x7df0` bit 2, and (when `GameClass+0x1a14c` == 0) target select open (`+0x7c4c`) or a sub menu open (`+0x6e18` > 1). When blocked while the byte is on, it shows system message 0xff once on the top message line (`+0x7c6c`).
- AUTO is not blocked per fight in code, but `LoadFormation` 0x3aba3c clears `+0x6e35` when the formation record's first boolean is set, so such battles start with AUTO off (I that the child byte is what gets restored: `BattleSceneInit` seeds `child[1]+0x12` from `+0x6e35`, so the write wins at init).

## Q36. AUTO persistence and display: V

- Persistent across battles: `BattleSceneEnd` 0x38310c saves `child[1]+0x12` into `+0x6e35`; `BattleSceneInit` copies it back to the new child. BattleClass lives in GameClass, so it survives until reset. A formation flag clears it (Q35).
- Drawn in two places: the AUTO button shows its pressed look while the byte is 1 (`JobsMenuButton::Draw` 0x3ac178 uses `+0x12` in the frame state), and a **blinking pill at (498,8) 140x40** (`BattleSceneInit`: id 200, `JobsMenuButton` type 3, `+0xb6` blink, text = the string at `*(GameClass+0x4de00)+0xfb0`, not decoded) whose `+0xc/+0xd` are set to the AUTO flag each tick by `BattleMain`. Tapping that pill (result id 200) clears AUTO. The pill sits in the same widget (`+0x6e38`) as the drawer, so it disappears if that widget's Draw is skipped (Q37).

## Q37. The bottom-right block: V

- One call: `MenuWidget::Draw(*(BattleClass+0x6e38))` near the end of `BattleDraw` 0x385244 (not `BattleMenuDraw`, not a separate `DrawWindow`). Panel chrome is drawn by the item's own `Draw` using its style. Under it, `DrawPlayerParamWindow` 0x387f48 has already drawn the party window as one wide window at (168,275) 472x109, so skipping the drawer reveals a full-width party window, and the rect 480..640 x 275..384 is free to reuse (hit rects of the three buttons do not move when only the draw is skipped; they are only reachable while the drawer is open).
- The auto pill (498,8) is in the same widget: skip per item, not the whole `MenuWidget::Draw`, if you want to keep it (or draw your own marker from `+0x6e35`).
- PAUSE exists in the original: button, state 5. Entering: the PAUSE result, **or** `GameClass::KeyTrigger(1)` in `BattleScene` 0x383b08 state 2 (so Trigger bit 0 is the pause key; this is why GAMEPAD says never send it in battle; Start can send it for one tick). State 5: `BattleSceneDraw` draws the dim fill and the "PAUSE" window, and **leaves on any touch release** (`GetTouchInfo()+0x10`), which also clears `child[2]+0x12` and returns `+0x6de8`/`+0x6dec` to 2. No key leaves it. A pad resume therefore needs a synthetic touch release (padui already does) or a direct write of the two state words = 2 and `child[2]+0x12` = 0 (I).

## Q38. Party window and ATB bars: V (ready colour: V in outline, I in detail)

- `DrawPlayerParamWindow` 0x387f48: window (168,275,472,109), one `DrawBorderWindow` row per party member (row height 105/party count), name at x 180 (the active menu character's row uses style 2 and a yellow (0xf8,0xf8,0) name over a white one), HP cur at x 320 (`BTLACT+0x30`), "/" and max at x 356 (`BTLACT+0x2c`), MP at 418, then the bar at x 422+. `DrawEnemyParamWindow` 0x388654 is the left enemy list; `DrawPlayerParamWindowTargetMode` 0x38778c replaces the party window in target select; `DrawSkillInfoWindow` 0x387bc0 replaces both in sub menus.
- ATB fill = `BTLACT+0x5b0` (current) / `+0x5b4` (max), with `BTLACT+0x2e0` = speed class choosing the pair of colours: below 0x10 cyan (0x10,0xa0,0xa0 / 0x28,0xf8,0xf8), exactly 0x10 white (0xd0.. / 0xf8,0xf8,0xf0), above 0x10 red. "Ready" = `+0x5b0 >= +0x5b4`, decided in `BattleScaduleMain` 0x38fd44 (it adds speed per tick, sets `+0x264` bit 0x80000 and calls `AddMenuQueue`). The gold look (colours 0x28,0x30,0x90 / 0xf8,0xe0,0x00) is chosen when the gauge is full and the flag byte `+0x266` & 0x38 is set (the 0x80000/0x100000/0x200000 phase bits). I that the doc's "yellow when ready" is that gold pair and the white/cyan seen "while filling" are the speed pairs.
- BTLACT base for party member i: `BattleClass + 0x1a8 + i*0x840` (13 slots; `+0x14` side: 0 = party). Status halfword `+0xb4` (bits 0xc0 = down), HP cur `+0x30`, max `+0x2c`, MP cur `+0x38`.

## Q39. Target list shape: V

The list is rebuilt by `InitTargetCursor` 0x396ee4 from `CreateTargetIDList` 0x38bfd0 each time the group changes (also when the live count differs, `SelectTargetExec` 0x393434 calls it again). Shape varies: one row per battler (row id = battler slot 0..12, +0x10) plus special rows with negative ids: -2 and -4 (text system message 0x1c6) are the "all" rows (all enemies, all allies; shown only when the spell allows it, flags `BattleClass+0x7c50` bits 1 and 3), -3 and -5 (text 0x1c7) and -6/-1 (text 0x70) are the other group rows. So yes, "all" is a row, and a selected -2/-4/-6 maps to modes 1 or 0xb / 5 / 8 in `SelectTargetExec` (V). Widget = `*(+0x6e70)` entry (command slot `+0x478` + 3); list = `+0x6e50` entry at the same index; ids 5 = row confirm, 2 = Back.

## Q40. Back pill: V

Created in `InitTargetCursor` 0x396ee4 (not `StartBattleMenu`, not `SelectTargetExec`): `JobsMenuButton(type 3, id 2, icon 1, text = system message 0x1b8, x 500, y 8, 136x40)`, the same slot as the member pill (the member pill belongs to the other widget, so they never coexist). The skill/item/equip lists have their own copy in `StartBattleMenuSkill` 0x392344 (same call; scrollbar at x 0x25a=602 in the same widget). Key: `KeyTrigger(0x400000)` already cancels in `SelectTargetExec`, `BattleMenuSkill`, `BattleMenuItem`, `BattleMenuEquipChange` (V), so the pill can simply not be drawn.

## Q41. The "hand <-> hand" pill: V for where, I for meaning

Also created in `InitTargetCursor`: `JobsMenuButton(type 0, id -5/-4/-3/-2, icon 0xa3, no text, x 4 (422 when mirrored, `+0x7de8` bit 2), y 233, 64x40, `+0xb5` = 1)`, drawn by `JobsMenuButton::Draw` as an icon button (button `+0xa8` = icon id, so the icon is that id; not a layout.dat record). Which id appears depends on the spell's target groups (`+0x7c50`): enemy group with allies allowed = -5 (`SelectTargetExec` calls `InitTargetCursor(4)`, ally group), enemy group with only "all allies" = -4, ally group with enemies allowed = -3 (calls `InitTargetCursor(0)`), ally group otherwise = -2; -2 and -4 call `ChangeTargetOne_or_All` 0x397af4 instead. So it is a group-switch / single-all toggle, shown only when the current command can do that. Not shown for single-group targets. An extra icon 0xa1 button (ids -2/-4, x 76 / 350) is created on "all" rows. A host key = write the widget result (`+0x40` = 1, `+0x44` = the id) or call `InitTargetCursor(this, 0 or 4)`. A vertical swipe over 20 px moves the row selection by one; horizontal swipe calls `ChangeTargetOne_or_All`.

**Correction (12-09 runtime): -5 shows on the ally list, -3 on the enemy list.**

## Q42. Skill list gem icon and empty rows: V

- Gem icon: the row's icon id (row +4), set in `CheckBattleMenuSkill` 0x392954: magic rows icon = `0x68 + 2*type` (+1 when unusable, the greyed variant) for magic type bytes 1..3 (`MGC_DATA +0x10`); item rows `0x3a + 2*category` (+1 greyed); drawn by `JobsMenuListControl::Draw` 0x3f4980 (`DrawIcon` at the cell's left, then the text at +8 px). Not a separate function.
- Empty slots: the list is created with the row count padded up to a multiple of the column count (2 or 3, `BattleClass+0x6fc4`) and `Draw` draws a **blank framed cell for every grid position without a row** (the `else` branch of the cell loop, same `DrawBorderWindow`). Rows whose magic/item id is 0 or less keep their frame and have no text. So blank frames are drawn (padding and empty ids); if the stored shots show none, the padding count was zero in that case (I).

## Q43. "Equipment" header row: V

It is **list row 0** of the item list (`BattleMenuItem` state `+0x6e18` == 3, list flag `+0xb8` = 1, row id -2, text system message 0x1b), drawn full-width and centred by `JobsMenuListControl::Draw` (header branch). It exists only when the command has the equip-change flag (`MGC`/command data flag from `StartBattleMenuSkill`, `+0x6e14` bit 1). Selecting it (result id 4 with `+0x48` = row 0, or the touch-up path in `BattleMenuItem` 0x394f34) calls `StartBattleMenuEquipChange(this, member+0x33)` 0x392f60 (hand 0/1 from member byte `+0x33`, meaning open, see B21), which enters state 4/5 (`BattleMenuEquipChange` 0x3954bc). Key: none. Back (0x400000) leaves equip view to the skill/item list. Flipping hands inside the equip view is a horizontal swipe (`+0x6e68`+0xb0 = 0/1) or its own buttons (id 6). Host options: select row 0 and send the id 4 result, or call `StartBattleMenuEquipChange` directly (I).

## Q44. Wait cue: V

`SetWaitKeyPress` 0x388d48 only sets `+0x38` = 1, `+0x3c`/`+0x40` and `+0x7df4` bit 0; `IsBtlWait` 0x384850 polls. Neither draws anything and no draw function reads `+0x38`: **no cue for that wait**. The visible cue in battle is the bottom message window (`BottomMsgDraw` 0x3874cc, window (0,275,640,109)): icon id 0x95 (the "more" arrow) bobbing at (580, 378..380) while a page is complete. Important: the page advance for bottom messages (`BattleMain`, state `+0x7d78`) reads **touch only** (`GetTouchInfo()+0x10` and `+0x14`, +4 lines per tap); `IsBtlWait`'s `KeyRepeat(0x100000)` path (needs `+0x3f` bit 0, set by the standard `SetWaitKeyPress` argument 0x01100020, minimum 6 ticks `+0x40`) is for the other waits. So a pad A press does nothing for bottom messages unless padui taps (I that padui already does; runtime check).

## Q45. BattleResult: V

`BattleResult` 0x384a8c is a three-state machine for the **drop list** only: state 0 adds the drops (`AddItem`) and calls the wait (6 ticks min, then A or touch release), state 2 counts a fade (+0x18 per tick, ends past 0xe7), state 100 sets `+0x6dec` = 4 (`EndBattle`). One press ends the wait; no skip-all key and no key other than `0x100000`/touch. `BattleResultDraw` 0x3855cc (top bar (0,0,640,32) with system message 0x108, window (48,53,544,200), item rows with icon `0x3a + 2*category`, name, count at +0xe0) draws **no tap cue**. The EXP/gil/level-up text before it comes from `BattleScaduleWin` 0x390560 (top message line `TopMessageDraw` 0x387360 / bottom messages, each waits as above). Touch-only paging for the bottom messages applies there too (Q44).

## Q46. Scripting a win for a fixture: V for the end test, I for the quickest write

`CheckBattleEnd` 0x388ff0 (called every tick from `BattleScaduleMain`/`BattleScadule`) counts BTLACT slots (13, stride 0x840 from `BattleClass+0x1a8`) with active byte != 0 and `(status halfword +0xb4) & 0xc0 == 0`, split by side (`+0x14`: 0 party, else enemy). Enemy count 0 -> win (flags `+0x7dec` |= 0x100, state `+0x6dfc` = 3, then `BattleScaduleWin`); party count 0 -> lose (|= 0x200, state 4).

- Instant win: for every slot with `+0x14` != 0 set `status halfword (+0xb4) |= 0x40` (or 0x80). The result chain should run (I: death animation skipped, EXP uses the enemy's data as usual).
- Natural win: set each enemy `+0x30` (current HP) to 1, set `child[1]+0x12` = 1 (AUTO, Q35) and let the party attack; it needs no battle script change but takes a few seconds.
- Data patch alternative: enemy HP lives in the monster body of `boot_data.dat` (TRIGGERS B27 recipe for fixture data patches).
- To stop at the drop list (`BattleResult`), wait for `+0x6dfc`/`+0x6dec` = 3 and `+0x6df4` == 2.

## I claims left (checked by whom)

Static (orchestrator):
1. Q33: the `JobsMenuMoveButton::TouchUp` thunk (`PTR_TouchUp_0055ecc8`) targets `MenuItem::TouchUp` 0x411f70, so the pill triangles set no result.
2. Q34: which of system messages 0x1d5/0x1d6/0x1d7 is PAUSE/ESCAPE/AUTO (the order here is derived from result ids and `CheckEscape`, the texts themselves are not read); text of the pill string at `*(GameClass+0x4de00)+0xfb0`.
3. Q34: meaning of `GameClass+0x1c` = 2 written by `BattleMain` while AUTO is on.
4. Q35: `LoadFormation` boolean (first byte of the formation record) clears AUTO; which formations set it (data walk of `form.bin`).
5. Q38: the white/cyan/red ATB pairs follow `BTLACT+0x2e0` (speed class) and gold means full gauge with phase bits; trace the writers of `+0x2e0` and `+0x266` to confirm.
6. Q41: ids -5/-4/-3/-2 and their group rules from `+0x7c50` bits (a `CreateTargetIDList` read would confirm bits 0..3 = enemy single/enemy all/ally single/ally all).
7. Q42/Q43: the equip-change flag that creates the header row (`+0x6e14` bit 1 from command data +0x1e) and the member byte `+0x33` meaning (open since B21).
8. Q46: that `status +0xb4 |= 0x40` is the K.O. bit (as `DeadBtlCharacter` 0x389d34 sets it) and the win path then runs.

Runtime (M):
1. Q30: writing `item+0x28` = 480.0 and `child[0]+0xa8` = 10 opens the drawer with no animation glitch, also mid-drag; the command list really appears with the drawer closed (screenshot).
2. Q32: `list+0xb1` = 1 on the battle command list draws the game hand at the selected cell (clipping, `+0x110` frame counter); the SetResultParam triple (1, 3, row) confirms a command.
3. Q35: toggling `child[1]+0x12` while the menu is open auto-commands the character and closes the menu; `child[3]+0x12` held 1 then 0 starts and cancels an escape (count `+0x7e88` ticks); boss block shows message 0xff.
4. Q37: skipping only `MenuWidget::Draw(+0x6e38)` leaves a clean full-width party window; sending Trigger 1 pauses and a write of `+0x6de8`/`+0x6dec` = 2 plus `child[2]+0x12` = 0 resumes.
5. Q41: host result write (`+0x44` = -5/-3) or `InitTargetCursor(0|4)` switches target group.
6. Q42: whether blank padding frames show in the skill grid in the stored shots.
7. Q44: whether padui's A reaches bottom-message paging (touch only in `BattleMain`).
8. Q46: the instant-win write reaches the result screen and the EXP/drop screens render.

**Step 3 check (12-08, worker M):** Q32 / I-item 2 V with a correction. `list+0xb1` = 1 alone is not enough: `JobsMenuListControl::Draw` takes the hand's column / row from the cell equal to `+0xf8`, and the command list opens with `+0xf8` = -1 (mode 0), so the hand would sit at cell -1 (clipped). The hand is shown by overriding the `+0xb1` test (CTRLUI_PRE 0x3f4f8c: w8 = 1, w24 = row, [sp+0x40] = column from padui's focus cell), no memory write, no state change; select-first lists (mode 1 / 2) also get `+0xf8` = focus (the first A then confirms). Shots: command list, skill list, target list. Q30's "opens with no selection" V (focus defaults to cell 0).
