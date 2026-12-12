# CTRLUI-B40: battle follow-up screens (target list, skill/item list) vs the docked command band (Q75)

Worker B, 2026-12-08 (B40). Static reading of `analysis/decomp/libjniproxy.c` (offset = Ghidra address - 0x100000) plus rodata floats read from the ELF. Nothing was run. V = read in code or data, I = inferred. All coordinates are the game's 640x384 logic space.

## Short answers

- (a) Target list: **same class** (`JobsMenuListControl`) as the command list, and **the same rect literal**: both copy the 16 bytes at rodata `0x16fbb0` = floats (498, 54, 140, 220) into list `+0x28..+0x34`. Same pitch rule 216/(g+5) = 43, cell 136 wide. So one rect/pitch change at that literal moves both. Its draw site is `SelectTargetDraw` 0x396300. The extras (Back pill, swipe pill, "all" button) are separate widget children at their own fixed coordinates and do not follow the list.
- (b) Skill and item list: **one list**, same class, built by the same function (`StartBattleMenuSkill`), but a **different rect literal** (`0x16f8c0` = (0, 56, 592, 216)). It ends at y 272, so it does not reach the band. But the game draws a full-width info window over y 275..384 while it is open, which does cover the band area.
- (c) Command list during target select / skill / item: **not drawn** (neither slid nor behind: the draw switch skips it).

## (a) Target-select list

### Class, widget, rect (V)

- `InitTargetCursor` 0x396ee4 picks `widget = *(BattleClass+0x6e70) + (cmdslot+3)*0x50` and `list = *(+0x6e50) + (cmdslot+3)*0x120`, with `cmdslot` = `*(*(+0x6e20)+0x478)`. It calls `MenuWidget::Finalize/Initialize`, `JobsMenuListControl::Release`, `Create(n_rows)`, then `AddItem(widget, list)`. The type is `JobsMenuListControl` (the decompile names it so, and Create/Release/Draw are that class's methods).
- Rect source: `_DAT_0016fbb0` / `_UNK_0016fbb8` are stored to list `+0x28` and `+0x30`. Rodata at file offset 0x6fbb0 holds floats **498.0, 54.0, 140.0, 220.0** (x, y, w, h). The only two users of that literal are `SetBtlPlayerCommand` 0x393e9c (command list) and `InitTargetCursor` (target list). Nothing else reads it. So it is a shared constant, not a layout.dat record and not a per-call literal.
- Differences from the command list, set in `InitTargetCursor`: result id (`+8`) = 5 (command list: 3); selection mode (`+0x18`) = 1 (command list: 0, the default); font (`+0xb4`) = 0xe always; columns (`+0xa8`) = 1; row count (`+0xa4`) = max(1, n). Everything else matches: cell width `+0xd0` = 136.0, half `+0xd8` = 68.0, `+0xe0` = 0x12, row height `+0xd4` = 216/(g+5) = **43** (`s_ListRowCountAdj` g = 0, B39), half `+0xdc`.
- Mode 1 (I, from B39's description of the mode-0 vs style-1/2 split): the first tap only selects a row and the second confirms. The command list confirms on the first tap. This matters only for touch; the host can send the result directly.
- Row ids: battler slot 0..12, or negative ids for the "all" and group rows (B32 Q39). The confirm is widget result `+0x40` = 1, `+0x44` = 5, `+0x48` = row; `SelectTargetExec` 0x393434 maps it through `SetSelectTarget` (V, with row id read from the row's `+0x10`).
- Rows: up to ~8 enemies or the party, plus one "all" row, at pitch 43. Five rows fit the 220 px pane (B39 maths), so **target lists with more than 5 rows scroll**. The list keeps the default `+0xb0` = 1, so the blinking scroll arrows draw (I, same default as the command list).

### Draw site (V)

`BattleMenuDraw` 0x388740: if `BattleClass+0x7c4c` (target mode) is set it calls only `SelectTargetDraw` and returns. `SelectTargetDraw` 0x396300 does `MenuWidget::Draw(widget at (cmdslot*0x50 + 0xf0))` (0xf0/0x50 = entry cmdslot+3, the same widget `InitTargetCursor` made), then draws the on-field cursors with `DrawTargetCursor` for the selected row. It skips the whole thing for one frame after a rebuild (`+0x7c68` > 0, set to 1 by `InitTargetCursor` callers). `BattleMenuDraw` itself is called from `BattleSceneDraw` 0x384fd8 (about line 63625) only when `+0x6e0c`, `+0x6e0d` are set and `+0x6dfc` == 2.

The selection hand on the field is `DrawTargetCursor` (world space, on the battlers), not the list's own hand. The list's `+0xb1` hand is 0 here (default), so there is no hand drawn in the list in the original (I: M's CTRLUI_PRE override from the B32 step 3 note draws one for the list).

### Can it be re-rected into the band's command slot? (I that it works, V for the mechanism)

Yes in principle: the rect and the cell sizes are all stored on the list object after `Create`, and `Draw`, `CalcTouchIndex`, `TouchDown` and the scissor read the list's own `+0x28..+0x34` and `+0xd0/+0xd4` (V, B39 Q74(b) and `Draw` 0x3f4980: scissor at (+0x28+2, +0x2c+2, w-4, h-4), the cells are drawn in list-local space under the item transform). There is no second copy of the rect.

Two ways to do it:

1. **Change the literal at 0x16fbb0** (and the pitch computation 216/(g+5) if the band slot has a different height): both the command list and the target list move together, with one change. The risk is that M's band code already holds the command list rect by a different mechanism (a post-`Create` patch). In that case the target list needs the same patch after `InitTargetCursor` (0x396ee4) returns, or in a hook on `JobsMenuListControl::Create` for the widget index cmdslot+3 (I).
2. Patch each list after creation (`+0x28/+0x2c/+0x30/+0x34`, `+0xd0/+0xd4`, and `+0xd8/+0xdc` as halves). Do it for both builders. Note both builders store the rect with two 8-byte stores, so a patch has to be after those stores.

If the slot is shorter than 220 px, rows past the slot height scroll, handled by the list. The hit-test margin test in `MenuWidget::Update` 0x4134a4 uses the item's own rect plus margin, so touch follows automatically (I). The row text width uses cell width 136 and `+0xd8` 68 half width; changing only the rect leaves the cell width at 136 (B39 notes the same).

### What else depends on position

| Thing | Where it is | Follows the list rect? |
|---|---|---|
| Back pill | `InitTargetCursor`: `JobsMenuButton(type 3, id 2, icon 1, text sysmsg 0x1b8, x 500, y 8, w 0x88, h 0x28)`, plus a `+0x38` literal (2, 8), a pill text offset (V) | No. Fixed top-right at (500,8). Key `KeyTrigger(0x400000)` already cancels in `SelectTargetExec` (V, B32 Q40). The pill can be hidden without a behaviour change. |
| Swipe pill (group switch) | `InitTargetCursor`: `JobsMenuButton(type 0, id -5/-4/-3/-2, icon 0xa3, x 4 (0x1a6 = 422 when `+0x7de8` bit 2), y 0xe9 = 233, w 0x40, h 0x28)`, `+0xb5` = 1, `+0xb0` = 0xa0 | No. Fixed at y 233..273, just above the 275 window. Shown only for spells that can switch groups (B32 Q41). |
| "All" button | same function: icon 0xa1, id -2/-4, x 0x4c = 76 (0x15e = 350 mirrored), y 233, 64x40, on "all" rows | No, same band as the swipe pill. |
| Touch rects on the field | `SelectTargetExec`: `StartTouchRectCheck`, then rects (0,0,498,384,id 10000) and (498,274,142,110,id 10000) and one rect per battler (id = slot) | These are the **field-tap** path (tap on a battler selects its row and a tap on background confirms the highlighted row). They are separate from the list's own touch. The 498-wide field rect now reaches the band's x range, so the band and the field rect overlap (I: whether `GetHitStartTouchRectID` prefers the list or the field, unknown; the list is handled earlier in `MenuWidget::Update` at the top of `SelectTargetExec`, V). |
| Enemy/party info windows | `BattleSceneDraw`: in target mode it draws `DrawPlayerParamWindowTargetMode` 0x38778c instead of `DrawPlayerParamWindow` + `DrawEnemyParamWindow` | Fixed to the bottom: window (0, 275, 640, 109), then one bordered row per party member at x 2, width 0x27a, height 105/party count. This covers the band area (see below). |

The Back pill and the swipe pill are children of the same `MenuWidget` as the list, so they are drawn by the same `MenuWidget::Draw` call and cannot be skipped separately without skipping per item (as in B32's note about the AUTO pill, I).

## (b) Skill / item list

- **Same list for skill and item (V):** `StartBattleMenuSkill` 0x392344 builds one list for both. `BattleClass+0x6e18` is 2 (skill, `BattleMenuSkill` 0x3949d8) or 3 (item, `BattleMenuItem` 0x394f34) depending on bit 0 of the command data word at `+0x20` (V: line `*(this+0x6e18) = 3` when `uVar4 & 1`). Widget and list are entry **cmdslot+1** (`+0x6e70` / `+0x6e50`), so a skill list and its target list are different widgets and Back from the target returns to the intact skill list.
- **Class (V):** `JobsMenuListControl`, result id `+8` = 4, mode (`+0x18`) = `GameClass+0x169d0` (a user setting), frame style `+0xac` = 2 (the list draws its own `DrawWindowFrame`, style 0x14), scroll arrows off (`+0xb0` = 0), columns 2 or 3 (`BattleClass+0x6fc4`, 3 when command data bit 2 is set), cell width = 0x24c / columns = 588/cols (294 or 196), row height = 0xd4 / (g+5) = **42**, half width 31.0 (`+0xd8` = 0x41f80000), `+0xe0` = 0x11. A scrollbar is added (x 0x25a = 602, y 0x40, w 0x1a, h 200) and a Back pill identical to the target one (500, 8, 136x40, text 0x1b8) in the same widget.
- **Rect source (V):** `_DAT_0016f8c0` / `_UNK_0016f8c8` stored to `+0x28/+0x30`. Rodata at 0x6f8c0 holds **(0, 56, 592, 216)**. It is a different literal from the command list one, so a change at 0x16fbb0 does not move it. Only `StartBattleMenuSkill` uses it (I: not exhaustively scanned for other readers).
- **Backdrop (V):** `BattleMenuDraw` case 2/3 and `DrawBattleMenuSkill` / `DrawBattleMenuItem` first call `DrawWindow(0, 0x38, 0x280, 0xd8)` = window (0, 56, 640, 216), then `MenuWidget::Draw(entry cmdslot+1)`. Equip-change states 4/5 draw windows (0,56,640,41) and (0,95,640,173) and widget entry 5 (`+0x6e70 + 400` = 0x190/0x50 = 5, V).
- **Overlap with the band (V for the numbers, I for the band top):** the list and its window span y 56..272 and x 0..640. That is **above** a band whose top is about 324 (4:3) or 344 (widescreen), so the list itself does not overlap the band. The scrollbar (x 602, y 64..264) and the Back pill (y 8..48) are also above. What does cover the bottom today:
  - `BattleSceneDraw`: when `+0x6e18` is 2..5 (skill, item, equip) it calls `DrawSkillInfoWindow` 0x387bc0 **instead of** `DrawPlayerParamWindow` + `DrawEnemyParamWindow`. That draws window (0, 275, 640, 25) with the member name, a count and the spell strings, and window (0, 300, 640, 84) with the description (`DrawWindow(0, 300, 0x280, 0x54)`, text at y 0x134 / 0x150). So the whole bottom y 275..384, full width, is replaced by the info panel. A band with top 324 is inside it.
  - In target mode the equivalent is the full-width party window at (0, 275, 640, 109).
  - So **yes, today both screens cover the bottom band area** (the main menu's own windows are gone and a full-width opaque window is drawn in their place). If M keeps drawing the band in its own pass after `BattleSceneDraw`, the band will be drawn over these windows; if M re-rects the enemy/party windows, these two replacement draws must be gated too (I).
- If the skill/item list is also to be docked, it is a big list (up to 3 columns x 5 rows, 588 px wide) that cannot fit a command-sized slot. It needs its own treatment (see static items).

## (c) Is the command list drawn while those screens are open?

**No (V).** `BattleMenuDraw` 0x388740 is a switch on `+0x6e18`:

- Target mode (`+0x7c4c` != 0): only `SelectTargetDraw`; returns before the switch.
- Case 1 (main): draws widget 0 (the command list) only when the countdown `+0x6e30` is 0 or less (it is set to 2 after a choice at 74883/74935 and 4 at menu start, 0x6e30 is decremented per frame in `BattleMenuExec`), so the list vanishes for a couple of frames when a command is chosen.
- Cases 2/3 (skill/item): the backdrop window and widget cmdslot+1 only.
- Cases 4/5 (equip): two windows and widget 5 only.

The command list is neither slid out nor drawn behind. It is simply not drawn. Its widget (entry 0) and list state stay in memory, so it reappears unchanged when the screen closes (Back sets `+0x7c4c` = 0 or `+0x6e18` = 1, V for the target Back in `SelectTargetExec` case 2). Touch input to it is not processed in those states either: `SelectTargetExec`, `BattleMenuSkill` and `BattleMenuItem` each run `MenuWidget::Update` for their own widget (V), not entry 0.

## Claims split: still I

Static (orchestrator, Capstone or further reading, no run):

1. Check the second store of the rect in `InitTargetCursor` and `SetBtlPlayerCommand` is a plain 2x8-byte store (Ghidra shows it; a Capstone look at the two sites, 0x396f..0x3970 region and 0x393f.. region, would confirm the literal is not later overwritten).
2. Confirm no other reader of the literals at 0x16fbb0 and 0x16f8c0 (scan for `adrp`+`add`/`ldr` into the two addresses).
3. Which of `JobsMenuListControl` virtuals (+0x10, +0x70) are called inside `InitTargetCursor` before the rect is stored (so a patch after `Create` is not undone by a later `Create`/`SetSize`). `SetSize` 0x3f3e98 exists, check whether it writes `+0x28..+0x34`.
4. Whether `MtxTouchPanel::GetHitStartTouchRectID` returns the first or the last registered rect on overlap (decides if the field rect (0,0,498,384) wins over the list; it is registered after the list is handled, so the list path normally runs first).
5. The exact function and row count limits: max rows `CreateTargetIDList` 0x38bfd0 can return (13 battlers + specials), to confirm when the target list scrolls.
6. `DrawSkillInfoWindow` 0x387bc0 layout: read all draw coordinates (only the two windows and two text lines were checked here).

Runtime (M):

1. With the docked band active, open Attack's target list: confirm the list rect really follows a change at 0x16fbb0 and the row pitch gives 5 visible rows; note whether the old (498,54) location shows a ghost.
2. Confirm the Back pill (500,8) and the swipe pill (4/422, 233) positions on screen with the new layout (are they readable, do they overlap the band at 324/344).
3. In target mode and in the skill/item screens, confirm whether the full-width window (0,275,640,109) or the info panel (0,275..384) draws over the band, and which draw order M's band pass has.
4. Tap on the field background (x < 498) while the target list is docked in the band's x range: does it hit the list or the field rect 10000?
5. Skill list with 6+ rows and 3 columns (command data bit 2): confirm 3-column cell width 196 and that the scrollbar at x 602 stays on screen.
6. Item screen with the Equipment header row (state 3) and the equip-change screen (states 4/5): confirm they do not touch the bottom band.

> Orchestrator check 12-09 (adrp + add/ldr q/d/s/x scan of .text): the rect literal 0x6fbb0 (Ghidra 0x16fbb0) is read only by `SetBtlPlayerCommand` and `InitTargetCursor`; 0x6f8c0 only by `StartBattleMenuSkill`. Static I item 2 is **V**.
