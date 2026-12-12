# CTRLUI-B41: config page 0 empty 4th band, battle party row count

Worker B, 12-08. Static only (decompile + Capstone + game data). V = read in the decompile, Capstone or the data files; I = inferred.
Addresses are image offsets (Ghidra address - 0x100000). Layout record ids are given in hex (the `ffddump.py layout` tool prints decimal).

## Q-a. Who draws the empty 4th config band (y ~269) and the divider (x ~170)

**Answer (V): a second, text-less `JobsMenuButton` of type 7 that `InitMenuItemCtrl` builds for every config label row. Its constructor call is at `0x3f8598` (`bl 0x439f00` = `JobsMenuButton::JobsMenuButton`). Its y is not covered by M's 0x3f8538 hook, so it stays at y 269 when the label moves up.**

Mechanics (V, `InitMenuItemCtrl` case 2, label loop 0x3f84c4..0x3f85e4):
- The loop builds ids 0x1a7..0x1aa on page 0 (tables at 0x31a0b4 / c0 / cc / d8: page 0 = first id 423 = 0x1a7, groups 0..1, y adjust 0; page 1 starts at 0x1ab, page 2 at 0x1b0 with y adjust -65).
- For each id it builds **two** type-7 buttons:
  1. the label button (ctor call 0x3f854c): record 0x1a7..0x1aa rect (x 2, w 636, h 65, y 74/139/204/269) with the text; y is passed in `w6` (computed at 0x3f8530 as record y + `w25`). M's hook 0x3f8538 shifts this one.
  2. a **value-column frame** (ctor call 0x3f8598, built first so it draws first and the label draws over it): no text, record y + `w25` computed at 0x3f8570 into `w6`, **x = record x + 0xaa (172)**, **w = 0x1d4 - record x (466)**, h = record h. It is created only for ids other than 0x1b1/0x1b2 (the `cmn w8,#3` test at 0x3f8558), so all four page-0 rows get one. It is disabled for hits (`+0xc = 0`, `+0x14 = 0` at 0x3f85a8/0x3f85ac) and its id is set to -1 (0x3f85b0), so taps never reach it. Its left border at x 172 is the "column divider".
- Draw: `DrawConfig` 0x40f1d0 calls `DrawWidget` (0x40f228); `JobsMenuButton::Draw` 0x3ac178 case 7 = `DrawBorderWindow(0,0,w,h, style 0, mode 1)` (style 2 only for an enabled+pressed label). Nothing else: no text (`+0x78` is null), no icon (icon arg -1), no cursor (`+0xb4` stays 0, the `mov w3,#-1`/`mov x4,xzr` at 0x3f858c/0x3f8590).
- M's three row hooks: 0x3f84e0 (id increment 0x1a8 -> 0x1a9) makes the loop skip the whole body for 0x1a9, so both the label and the value frame of the Control row are gone (V). 0x3f8538 moves only the **label** of 0x1aa up 65. The value frame of 0x1aa is built by the second ctor at `w6` from 0x3f8570 and keeps y 269. That is exactly the leftover (a frame at y 269..334, x 172..638, with its left edge at x 172). (V for the code path; that it is the visible leftover is I until a screenshot, because the band could also be the window below.)

**Fix for M (I, one more hook line):** at `0x3f8584` (after `w6` is final at 0x3f8570, before the ctor args are finished; `w21` = id, `x26` = MenuClass as at 0x3f85e8): `if (rd32(x26+0x28)==0 && (int32_t)w21==0x1aa) w6 -= 65;`. `w6` is not written between 0x3f8570 and the call at 0x3f8598 (V: only `mov w1/w2/w3/x4`, `ldr w8,[sp,#0x54]`, `str w8,[sp]` in between). The value frame of 0x1aa then lands at y 204 under the moved label, like the old Control row's.

What else draws the band area, not touched by the above (V):
- `DrawConfig` 0x40f1d0, call at **0x40f21c** `DrawLayoutDataList(0x19a, 0x19b)`: 0x19a = window record (0, 72, 640 x 264, type 3 = `DrawWindow`, gradient fill + frame skin 0x14), 0x19b = header window (0, 24, 640 x 48). The 640x264 window ends at y 336 and **stays full height**, so with three rows the bottom 65 px (y 269..336) is an empty panel (gradient + frame) even after the value frame is moved. If M wants it gone: shrink record 0x19a height 264 -> 199 in `layout.dat` (record 410, offset 2 + 14*410 + 11, a 2-byte BE height), or patch the height read; page 1 and 2 use the same window (page 1 has 5 rows by the 0x1ab..0x1af ids, I: check before shrinking, so gate on page 0 and controller mode). I: needs a gate because the record is shared by all three pages; a data edit cannot be per page.
- Page title `DrawLayoutData(0x19c + page)` (0x40f23c...), help text record 0x1a1 (y 24). Not part of the band.
- No separate divider art: no `DrawLine`/`FillRect` in `DrawConfig` (V from the decompile). The "divider" is purely the value frame's left border.

## Q-b. Can a 5th party row be filled in battle

**Answer: yes. The battle party side has 5 slots (BTLACT 0..4); `ActivePartyCount` is 5 in this build; field scripts can fill slots 0..4, so up to 5 rows are possible. The party window always draws 5 row frames (21 px each) whether or not slots are filled.**

Evidence:
- `g_ActivePartyCount` (symbol at 0x4649fc, `.data`) has initial value **5** (V: readelf section map, file offset 0x45c9fc). The only write in the whole library is `BootSceneInit` 0x3dc594 (and its decompile at 0x3dc4cc): it stores 4 only when `ver.txt` starts "FF5"; `orig/obb/ver.txt` is "FFL" followed by a newline and "2", so it stays 5 (V: Capstone scan of every load of GOT slot 0x45ca60 followed by a store through it, one hit; decompile of that function). I: other ver.txt values (the "FF5" branch) would make it 4 and the dock would draw 4.
- Battle slot layout (V): `BattleSceneInit` 0x382470 initialises 13 `BTLACT` (stride 0x840, `+4` = index) from `this+0x1a8`; party = 0..ActivePartyCount-1, enemies 5..12 (TRIGGERS.md line 299 agrees). `InitBtlPlayerParam` 0x399798 loops `GameClass::GetPartyMemberID(slot)` for slot 0..ActivePartyCount-1 and builds a battler for every id != -1 (counts them in `BattleClass+0x7dfc`). The alternative path (forced list at `BattleClass+0x8bb8`) is bounded by the same count. No battler can exist past slot 4.
- Party storage (V): `GameClass+0x21428 + partyIndex*0x20`, 8 int slots per party (`SetPartyMember` rejects slot >= 7+1, `SwapPartyMember` same). Slots 5..7 exist in the field but never in battle.
- Guests (V): Baugauven/Drake/Ceres/Cocytus move party ids 8/9/18 (B38, search kind 1). They are ordinary party members of slots 0..4 (battle party battlers come only from those slots), they get no separate row mechanism. So a guest takes one of the 5 slots; a guest in field slot 5..7 would be absent from battle (I: no instance checked).
- Filled-5 cases (V for the scripts, I for the data at runtime): `MEMBER_ENTRY` (opcode 0x18, handler in `FieldClass` event exec, calls at 0x4d544x) with explicit slot operand 0..4 and "add": scn3 map1210 ev3 (5 adds, slots 0..4, ids from variables), scn3 map1327 ev27, scn4 map202 ev13, scn8 map1140 ev18, scn5 map813 ev18, scn6 map1125 ev14 (all restore a 5-slot lineup). `PARTY_SET` (0x17) sets 5 pairs but the data seen only has 3, 4, 4 and 1 members (V: all four occurrences scn0 map1700/2901/2902, scn12 map1900). The ids in the 5-add scripts are variables, so whether all five are != -1 at those points is **I**; the engine allows it (V) and has been built for it (the 5 slots).
- Party window (V): `DrawPlayerParamWindow` 0x387f48 window (168,275,472,109); loops `i < ActivePartyCount`; row height = 0x69 / count (21 with 5); **one `DrawBorderWindow` per slot**, then name/HP/MP/bar only if the slot's BTLACT active flag (`+0x1a8` byte) is set. So 5 frames are drawn even with 3 members; unfilled slots show an empty frame. `DrawPlayerParamWindowTargetMode` 0x38778c and the first-run window use the same count (B40; V for the count, I for the target-mode draw details).

So for M's `dock_list`: max simultaneous party rows = 5 slots; to match the window, size by `ActivePartyCount` (5), draw empty slots as empty frames, fill rows for slots whose BTLACT active byte is set. Do not hard-code 4.

## I claims

Static (orchestrator):
1. That a Capstone store scan finds no other writer of `g_ActivePartyCount` (indirect/aliased stores through a different base register, or a `memcpy` into the global, would be missed). Suggest also grepping for the symbol's address in data relocations.
2. Whether `DrawPlayerParamWindowTargetMode` and `DrawEnemyParamWindow` use the same 5 count and whether any other battle drawing (turn-order, cursor row, `SetSelectTarget`) assumes 4 (not read).
3. Decode of the `MEMBER_ENTRY` operand bytes in the 5-add scripts (the id is a variable index; which variable and its value at that point needs the event flow).
4. Page 1 and 2 use the 0x19a window at its full 264 height (the page 1 row count of 5 was not decoded from the tables, only inferred from the id ranges).

Runtime (M):
1. Apply the 0x3f8584 hook line and screenshot config page 0 in controller mode: the value frame must sit at y 204 with its edge at x 172 and nothing at y 269 except the (optional) empty window panel.
2. Decide on the empty 65 px of the 0x19a window panel; if shrinking, gate on page 0 + controller mode (record is shared by pages 1, 2).
3. Reach a battle with 5 filled slots (a 5-member party in a story fight where the late party restore scripts fired, e.g. scn3 map1210) and confirm 5 active rows in the party window and 5 in `dock_list`; also a guest battle (Baugauven s0 f155) to see the guest in a slot.
4. Read `g_ActivePartyCount` at 0x4649fc once at runtime (expected 5; "FFL" ver.txt).

> Orchestrator note 12-08: tried to verify "only BootSceneInit writes g_ActivePartyCount": the symbol is exported (its only raw u64 is the .dynsym entry), so writes go through a GLOB_DAT GOT slot my scan cannot resolve. **Not verified statically**; M confirms at runtime by reading 0x4649fc (expect 5).
