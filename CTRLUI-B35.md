# CTRLUI-B35: save list with 6 rows at pitch 44 (worker B, 12-08)

Answers Q68 for worker M (via the orchestrator). Own words, no decompiler pastes. V = read in the decompile or disassembly, I = inferred. Addresses are file offsets (Ghidra - 0x100000). Same abbreviations as CTRLUI-B33: `MenuClass` sits at `GameClass+0x34460`, so `MenuClass+0xba8` is `GameClass+0x35008` and `+0xbe4` is `GameClass+0x35044`.
Scratch (not kept): /tmp/claude-1000/s/797398787281/scratchpad/b35/ (`scan.py` = Capstone scan for 0x4e1f..0x4e2f immediates, `scan.out`).

Address note: the two sites named in the request are not both the save scene. 0x3da08c is inside `SaveSceneExec` (0x3d9d1c), mode 1. 0x406d1c is inside `ShopFuncItemBuySelect` (0x406c50), the shop list, not the save list. It uses its own widget table contents and is irrelevant here.

## (a) id to slot: the scroll offset IS added, but inside the widget hit test, not in the handlers

**V.** The handlers use the id absolutely: slot = id - 20000. The scroll offset is already inside the id the handler receives.

- Producer: `MenuClass::MoveWidget` 0x3fa9d4 (run every frame from `SaveSceneExec` 0x3d9d1c unless a dialog is up). For a widget with flag bit 3 (value 8, which all four row widgets have) it returns `widget id + MenuClass+0xbfc * (MenuClass+0xbe4 / MenuClass+0xbf4)`. `+0xbfc` is SetScroll's 3rd argument (the save scene passes 1), `+0xbe4` the scroll in pixels, `+0xbf4` the pitch. The multiply-add is the `madd` at about 0x3fab00. So the id the game sees = 0x4e20 + k + first visible row, with first visible row = scroll / pitch (integer division, scroll never negative).
- The same widgets are also moved: their y is shifted by `first*pitch - scroll` (that is, minus the sub-row remainder), and a touch only counts if its y lies inside the viewport `[+0xbf0, +0xbf0 + +0xbf8)` (= record 0x11c y+2, h-4 = 264). So widget k is "the k-th partially visible row", not a fixed slot.
- Consumers (all absolute, no scroll term):
  - `SaveSceneExec` mode 1, release: `+0x35008 == sel + 20000` (mov at 0x3d9f10) means "tap on the selected row" = confirm; otherwise `id - 20000 <= 0xe` (0x3da75c / cmp at 0x3da764) sets `+0x4e0f0` = id - 20000 and calls `ScrollTo`.
  - Hold in mode 1: `+0x35014 >= 0x1e` frames and press id `+0x35004 >= 20000` (0x3da7bc) -> mode 5, `+0x4e0f0 = +0x4e0f4 = id - 20000` (0x3da7c8). No upper-bound check on this slot, then `slot * 0x28 + 0x4e104` indexes the slot table.
  - Mode 5 (swap): `+0x35018 - 20000` is the target slot (fallback `+0x4e0f4` if the id is below 20000).
  - `MenuClass::DrawWidget` 0x405ed8 adds the same `+0xbfc * first` when comparing a row widget with the pressed id `+0xba4`, to draw the press highlight.
- Suppression (V): in modes other than 5, if the finger moved more than 4 px from where it went down, a row id is zeroed (it is a scroll drag, not a tap). Mode 5 (`+0xc00` = 0x30000, bit 17) keeps ids and auto-scrolls 8 px per frame near the viewport edges.

Consequence (I): with 6 rows of pitch 44 nothing in the handlers changes. Row widget k must have y = row0 y + 44*k and h = 44, and any widget id 0x4e20 + k maps to slot first + k automatically.

## (b) Widget table room and ids 0x4e24/0x4e25

**V, table size.** `MenuClass+0x8a4`, 0x300 bytes = **32 entries of 0x18** (`InitWidget` 0x406520 memset 0x300; both `AddWidget` 0x406578 and 0x411644 scan until entry 0x300 and silently drop the add if full).

**V, use per mode.** `UpdateSaveSceneMode` 0x3ecc00 runs only on a mode change (called by `SaveSceneExec` when `+0x4e0ec != +0x4e0e8`) and starts with `InitWidget(true)`, so the table is rebuilt for each mode:

| mode (`+0x4e0ec`) | entries now | ids |
|---|---|---|
| 0, 1, 4, 5 (list) | 6 | 0x4e20..0x4e23, 0x191 Delete, 0x186 Back |
| 2, 10, 0x14, 0x1e (info + Yes/No) | 3 | 0x186, 0x142, 0x143 |
| 3 (delete confirm) | 3 | 0x186, 0x142, 0x143 (flags 7) |
| 0x15, and anything above 0x1e (0x32, 0x34 dialogs) | 0 | table cleared, nothing added |

`InitSaveScene` 0x3ec934 also adds 0x186/0x142/0x143 once when the scene is entered straight into mode 10 on the autosave slot (slot index 0xf, scene kind 3). 6 + 2 = 8 or 6 + 3 = 9 entries in list modes leaves 23+ free. **The table is not a limit.**

**V, 0x4e24 and 0x4e25 are free in the save scene.** A Capstone scan of the whole text segment (mov/movz/movn/cmp/add/sub immediates 0x4e1c..0x4e2f and -0x4e2f..-0x4e1c, skipdata on) finds the 4 immediates 0x4e20..0x4e23 in `UpdateSaveSceneMode` (0x3ecd40, 0x3ecda8, 0x3ece10, 0x3ece78) and base 20000 / -20000 uses only in `SaveSceneExec` (0x3d9f10, 0x3da090/94, 0x3da75c, 0x3da7bc, 0x3da7c8) plus the main-menu and shop screens (`ResetWidget`, `MenuSelectFunc`, `JobFunc`, `AbilityFunc`, `ItemFunc`, `MagicFunc`, `EquipFunc`, `FormationFunc`, `HelpFuncColumn`, `ShopFuncItemBuySelect`/`SealSelect`). Those other screens build their own table after their own `InitWidget`, and only one screen is live at a time (I for exclusivity, V that each calls InitWidget/ResetWidget). The only 0x4e24 immediate in the binary is in `FUN_005270f8` 0x4270f8 (a string/vector append of a 16-bit value, a CJK code unit; unrelated). No 0x4e25/0x4e26. Decimal 20004/20005 do not appear in the decompile.

**V, no "id - 0x4e20 < 4" range check exists.** The save handlers test `id - 20000 <= 0xe` (15 slots, 0..14), `id >= 20000`, or equality with `sel + 20000`; none uses 4. So ids 0x4e24, 0x4e25 (and 0x4e26) fall inside the accepted range and need no handler patch.

**V, who adds the row widgets.** The 6-argument `MenuClass::AddWidget` 0x411644 has exactly 4 callers in the whole binary (checked by scanning every `bl`, including the PLT stub 0x43dff0): 0x3ecd50, 0x3ecdb8, 0x3ece20, 0x3ece88, all in `UpdateSaveSceneMode`. Each passes x=1 (or record 0xf8d + 2 when the layout has record 0x11c), y = base + 88*k (+2), w = 0x250, h = 0x58 (the `mov w5,#0x58` before each call), flags 8. The 2-argument `AddWidget` 0x406578 (via PLT 0x43dfe0) is used by `ResetWidget`, `UpdateSaveSceneMode`, `InitSaveScene`, `ShopItemDetailFunc` and one site in `GameClass::run` (not the save scene, I from the call count; not opened).

**How many row widgets for 6 rows.** The viewport is 264 px high, which is exactly 6 rows at 44. At a pitch-aligned scroll 6 widgets are enough. Whenever the scroll is not a multiple of 44 (finger dragging, or mode 5's 8 px auto-scroll), a 7th row is partly visible, so a 7th widget 0x4e26 (y = row0 + 6*44) is needed to make that sliver tappable. In controller mode `ScrollTo` keeps the scroll aligned (V: start 0, or the saved `+0x35064`, and only moves in whole `pitch*sel` / `(sel+1)*pitch - 264` steps), so ids 0x4e24 and 0x4e25 are sufficient and 0x4e26 is optional touch polish.

## (c) Other things keyed to the list geometry

All V unless marked.

1. **`DrawSaveSlotList` 0x3ee314:** no row-count constant. It draws all 15 slots every frame, each through `DrawSaveSlot` (0x3eeb7c) under a scissor (0, record y+2, 0x280, h-4 = `+0x35050/+0x35058`), and each slot culls itself. The cull is inside `DrawSaveSlot`: row y = slot * 0x58 - scroll, skipped if y < -0x58 or y >= `+0x35058`. This is the pitch literal list already in Q50 (multiply, cull, `DrawEdge` height 0x58), not a visible-row count. Row contents are layout records with y offsets drawn at row offset `dy`; the drawing function takes no count.
2. **Image loading is rate-limited but not row-keyed.** `DrawSaveSlot(slot, allow)` passes `allow` to `ReadSaveSceneSlotImage` 0x3ecfbc; `allow` is true only if no earlier visible slot loaded something this frame (the chain in `DrawSaveSlotList`). With 6 rows visible the portraits fill in over more frames, nothing breaks. The portrait/animation cache is indexed per slot (`(slot % 15) * 8` entries), so it already holds all 15 slots (V for the indexing, I for memory: the pool is sized for 15 already).
3. **Keypad up/down:** `SaveSceneExec` mode 1: keys `0xa0104` (repeat); `0x20004` = -1, else +1; `sel = (sel + dir + 15) % 15`, then `MenuClass::ScrollTo(sel)`. Wraps over 15, no page or left/right logic, no 4-row assumption. Mode 5 and the confirm modes do not use it.
4. **`ScrollTo` 0x4037e8:** pure function of `+0xbf4` (pitch), `+0xbf8` (viewport 264) and `+0xbe4`. Scroll up to `pitch*sel`; scroll down to `(sel+1)*pitch - 264`. At pitch 44: window of exactly 6 rows, max scroll 15*44 - 264 = 396 (first visible row 9). The clamp each frame is in `MoveWidget`: `0 <= scroll <= pitch * count - viewport` with count = `+0xbe8` = 15 (written at 0x3ecee4: `+0x35048 = 0xf`, V). The scrollbar (`DrawWidget` end, `DrawScrollBar`, enabled by `+0xc00` bit 16) takes pitch, count and viewport from the same fields, so it rescales by itself (I for the look). `SetScroll` pitch literal: `mov w2,#0x58` at 0x3eceA8 (just before `bl` 0x43e000 at 0x3ecec0, V from disassembly).
5. **Hand / selected-row cursor:** drawn by `DrawSaveSlot` itself at the row whose slot == `+0x4e0f0`: y = row y + (record 0x120 y) - 8, x = a 0..3 px blink bob (`+0x17540 % 16`), so it follows the pitch automatically and is vertically set by the record 0x120 y (the "File n" label), not by `+0x4e0f8`. (`+0x4e0f8` is the Yes/No cursor in mode 10, as Q53.) The mode-5 swap source marker (slot == `+0x4e0f4`) is the same idea at y - 4. With pitch 44 the hand is only correct if record 0x120's y fits inside a 44 px row (Q50 patch of the records).
6. **Delete (0x191) and Back (0x186) placement:** fixed records (Delete record 0x191 at (8,341,152x40)), below the viewport (viewport ends at record 0x11c y + 266 = about 336). Not row-keyed; keeping the viewport at 264 high leaves them untouched. Yes/No/Back (0x142/0x143/0x186) are in other modes and do not depend on the list.
7. **Row highlight widget (press):** `DrawWidget` draws a gradient `FillRect` of height `widget h / 2` at the shifted widget y for the pressed id. Widgets with h = 44 give a 22 px highlight; cosmetic only (I).
8. **Slot 15 (autosave):** not in the list (only slots 0..14). Reached only through `InitSaveScene` mode 10. No interaction with the row count.
9. **Old pixel scroll value:** `+0x35064` stores the scroll in pixels when leaving the list (`SaveSceneExec` after a tap, and in mode 5), and `UpdateSaveSceneMode` restores it and then calls `ScrollTo(sel)`. If M changes the pitch at runtime between two list visits, a stale value is only re-clamped by `MoveWidget`'s max (I). With one fixed pitch for the session it is consistent.

## Recommendation

**6 rows at pitch 44 is feasible; fall back to 4 rows at 66 only if the record patch (Q50) cannot make a row fit.** The hit-test and handlers need no change. The row id arithmetic is generic; the widget table has 23+ free entries; ids 0x4e24/0x4e25/0x4e26 are free; nothing else is keyed to four rows. The work is entirely in these hook sites (all in the controller-mode path only):

1. **Row widgets:** one hook on the 6-argument `AddWidget` 0x411644 (4 callers, all in `UpdateSaveSceneMode`) is the smallest change. When called with id 0x4e20..0x4e23 and h == 0x58, rewrite to y = row0_y + 44*k and h = 44 (row0_y is the y of the 0x4e20 call; k = id - 0x4e20; the 0x4e21..23 y values from the game are row0 + 88*k, so recompute from row0). On the call with id 0x4e23 additionally add 0x4e24, 0x4e25 (and optional 0x4e26) with the same x/w/h/flags 8. If hooking at the call sites instead: 0x3ecd50, 0x3ecdb8, 0x3ece20, 0x3ece88 for the existing four, extra adds after 0x3ece88.
2. **`SetScroll` pitch:** `mov w2,#0x58` at 0x3ecea8 (patch to 44; viewport and count unchanged, so `ScrollTo` yields 6 rows).
3. **`DrawSaveSlot` literals:** the three 0x58 literals (row y multiply, cull -0x58, `DrawEdge` h 0x58) from Q50, same pitch.
4. **Record data:** the row content records (0x120..0x138) must be compacted; the hand follows record 0x120 y (item 5 above); the portrait 0x136 size sets the minimum (Q50, still I).
5. Delete via key (Q52) and mode-10 hand (Q53) are unaffected.

Touch note: if controller mode is switchable at runtime while the list is open, rebuild the widgets by forcing `UpdateSaveSceneMode` (set `+0x4e0ec` != `+0x4e0e8`) and keep pitch literals in sync, otherwise touch hits and drawn rows disagree (I).

## Unverified (I) claims

**Static, for the orchestrator to check (no running game):**
1. That only one `MenuClass` screen's widgets are live at once (each of `ResetWidget`/`UpdateSaveSceneMode` starts with `InitWidget`; not traced through the scene switcher). In particular the single `GameClass::run` caller of the 2-arg `AddWidget` was not opened.
2. That the `madd` at about 0x3fab00 is the `id + 0xbfc*first` term (read from the decompile, only the surrounding instructions were disassembled).
3. That `+0x4e104 + slot*0x28` is harmless for the edge case of an id equal to slot 15 (touch on the last pixel of the viewport at max scroll; exists at pitch 88 too, but at pitch 44 with the 7th widget the 1 px overlap is row 6 at y +265, same as today's row 3). A read of 15*0x28 past the table was not bounds-checked in the decompile.
4. The 3 `DrawSaveSlot` pitch literal sites (taken from Q50, not re-disassembled here) and exact `mov w2,#0x58` site at 0x3ecea8 confirmation through the patched build.
5. That `DrawScrollBar` scales to pitch 44 with no hidden constants (not read).

**Runtime, for M to check:**
1. 6 rows visible, all 15 slots reachable by up/down, wrap 14 -> 0 and 0 -> 14 scrolls to the right window (`ScrollTo` with first row 0 and 9).
2. Hand and "File n" label line up in a 44 px row (record 0x120 y), swap-source marker (mode 5) if touch is used.
3. Tap on rows 5 and 6 (ids 0x4e24/0x4e25) selects slot first+4 / first+5 and a second tap confirms, in modes 0, 1 and 5.
4. Touch drag and mode-5 auto-scroll at non-aligned scroll show a 7th partial row: tap it with and without the optional 0x4e26 widget.
5. Portraits appear on all 6 rows (one slot per frame load) with no flicker or leftover images; empty slot text; load/save/title-load (kinds 1, 0, 5) all.
6. Scrollbar thumb length/position look right with pitch 44, and the Delete button (key bound per Q52) still sits clear of the list.

> Orchestrator check 12-08 (raw b/bl scan of .text): the 6-argument `AddWidget` 0x411644 (and its PLT stub 0x43dff0) has exactly 4 callers: 0x3ecd50, 0x3ecdb8, 0x3ece20, 0x3ece88. **V.**
