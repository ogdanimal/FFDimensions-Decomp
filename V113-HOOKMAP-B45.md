# 1.1.3 hook and offset map (B45, 2026-12-08)

Worker B45, static only (Capstone, ELF tables, the new Ghidra output for 1.1.3; nothing built or run).
Machine-readable result: `docs/decomp/v113-hookmap.tsv` (columns kind, symbol_or_struct, v120, v113, confidence, host_file:line, note).
**V** = matched by call target or constant and checked; **I** = by position / structure only; **?** = not found. 1.1.3 code addresses are
written with the Thumb bit cleared (every game function in 1.1.3 is Thumb; add 1 for a function-pointer value). `a|b` = more than one site.

## Status: PARTIAL

Done: all 242 code addresses mapped to their enclosing function, all function entries (V), all points that sit on or right after a `bl`
(automatic, call-sequence alignment), about 12 hand-checked hard points, a statistical struct-offset map, data addresses.
Not done (resume here): 57 mid-function points still `?` (only a 1.1.3 range is given in the TSV note), and per-use verification of the
struct offsets (the small widget/item offsets below 0x100 especially).

## Method

1. Host addresses: every `0x3xxxxx-0x4xxxxx` literal in `src/**` and `tools/recomp/ffdrecomp.py` (237) plus the `f_xxxxxx` forward declarations
   (5 more: ResetScissor, AddWidget(6 ints), operator new, JobsMenuButton ctor, the Rand wrapper). Enclosing function from the 1.2.0 `.dynsym`.
2. 1.1.3 function = same mangled name (all 133 hooked functions exist by name, signatures identical, so no overload problems).
3. Mid-function points: a recursive-descent Thumb disassembler (follows branches and the `adr/ldr/adds/mov pc` switch idiom; B44's linear sweep
   decoded literal pools and tables as code, so its 1.1.3 call counts were too low) lists the calls of both functions with PLT/veneer stubs resolved to
   names; `difflib` aligns the two call sequences. A point on a `bl` or right after one is mapped through the aligned call (V if both neighbours
   align too, else I). Others got hand work with literal-pool constants (e.g. 586.0, 480.0, 658.0, 640.0) and with the Ghidra C.
4. Struct offsets: Ghidra C of 1.2.0 and 1.1.3 for 2,882 same-named functions; lines were reduced to a skeleton (calls, comparisons, constants), aligned
   with `difflib`, and each pair of offsets on aligned lines gave one vote. 1.1.3 offsets in the Ghidra C appear as `DAT_000cXXXX`: the value is the
   32-bit word at (XXXX - 0x10000) in the file (Ghidra's image base is 0x10000 for data, 0 for the function headers). Top vote with at least 3 votes and a 2:1
   lead = `I`; 2 votes = `I?`.

## Counts (TSV rows)

| kind | V | I | ? |
|---|---|---|---|
| fn_entry (function-entry hooks and calls) | 103 | 0 | 1 (Rand wrapper) |
| patch_at_call / patch_after_call (`bl` points) | 39 | 33 | 0 |
| patch_mid (inside a function, not on a call) | 3 | 6 | 57 |
| data (globals, GameClass offsets) | 3 | 0 | 2 |
| struct_off | 0 | 55 (+16 `I?`) | 57 |

## Hard cases and what changed in the logic

- **Registers are not portable**: every ctrlui/enhance hook reads or writes `x0..x30`, `w`/`s` registers at the patch point. 1.1.3 is Thumb-1 soft float:
  floats are core registers, args r0-r3 then stack, many values live in stack slots (`[sp,#0xec]`), and `push/pop` moves hide the register
  names. Each patch point needs a new body, not just a new address. The `ctx_t` register file also changes (32-bit, r0-r12, sp, lr).
- **BattleMain 586.0 / 480.0 panel stores (0x384304 / 0x384840)**: 1.2.0 shares one store; 1.1.3 has two copies of each (0x7f00e, 0x7f09c for 586.0 and
  state 8; 0x7efb8, 0x7effa for 480.0 and state 0xa). Item x is at +0x1c (1.2.0 +0x28), y +0x20.
- **BattleScriptExec** (0x38c790 opcode 0x53 mode 2, 0x38e518 opcode 0x50 mode 3): found through the MoveActionPos/MovePos call and the BTLACT base store
  (+0x5ec/+0x5f0, 1.2.0 +0x63c/+0x640). BTLACT type field is +0x10 (1.2.0 +0x14). Opcode 0x53's x stays in a stack slot, so the hook must patch memory.
  Confidence I; the opcode numbers were not re-verified through the 1.1.3 switch table.
- **SetBtlEnemyParam 0x39b4b8**: logic differs. 1.2.0 builds a sprite-centre position and stores it; 1.1.3 stores the argument x/y directly (0x917a0..0x917aa).
  The widescreen "compute s" hook only needs the formation table, so any point after that is fine, but the log line has nothing to print.
- **InitBtl 0x383fe8**: after `bl InitBtlStatus` = 0x7ecb6 (V). BattleClass flag word +0x7de8 maps to +0x7390 (3 votes, I); BTLACT stride 0x840 -> not found yet.
- **AddWidget 0x406624**: 1.1.3 table is MenuClass+0x810, 32 entries of 0x18 (id,x,y,w,h,flags); the x store is the second store (0xdee70). Layout
  records read: params 2,3,6,7 (same as 1.2.0's reading of records 390-392? unverified).
- **MenuWidget::Update 0x4135a8** (IsPointIn(touch,0,0,640,384) widened to the wide canvas): 1.1.3 has only one IsPointIn call in Update (0xe91b8, the item test),
  so the press-start area test probably does not exist; check the C before porting this part of widescreen.
- **TitleScene taps (0x3daf30/40)**: the 572 and 640 literals do not occur in 1.1.3's TitleScene; its hit tests are coded differently (open).
- **Battle bottom band** (DrawPlayerParamWindow/DrawEnemyParamWindow literals 168,275,472,109 etc.) and the BattleClass+0x6e38 drawer: 1.1.3 draws them with
  different call sequences (jaccard 0.6-0.7). The 0x6e38 drawer widget maps to 0x640c (1 vote, `?`). Treat the whole fix-5 battle band as a re-read.
- **SetTriggerKeyPush card hit test**: fdiv/fmul are `bl __aeabi_fdiv/fmul` calls (0xacf2e, 0xacf34 plus the 640.0 literal at 0xacf32), so the hook edits r0/r1.
- **JobsMenuSlidePad::Update 658.0 clamp**: the literal is at 0xedf34 (V).
- **Functions with the most different call sets** (rough flag, jaccard under 0.7; GL wrapper functions show 0.0 only because 1.2.0 resolves GL calls as
  import stubs): DrawMiniMap, SetNextMode, CalcSubDir, SlidePad::Update, AddItem, MoveCharaControl, MoveEventScript, SetTriggerKeyPush, DrawMapField,
  DrawTargetCursor, SetWorldMapParam, MoveMainProcess, BattleSceneInit, MoveMessageSelect, DialogExec, MainDraw, SaveSceneExec, BattleScriptExec,
  DrawPlayerIconList, SetBtlEnemyParam, DrawSaveSlot, DrawMainMenu, CalcDir. Full table in the TSV notes (`LOGIC:` tag; 73 of 133 below 0.8).
- **Data**: `g_myApplet` 0x465268 -> 0x28c808 (4 bytes), `g_ActivePartyCount` -> 0x28c0e0, `g_FiledMiniMapPosition` -> 0x28c0dc. The 1.2.0 host reads GOT slots
  (0x45ca60, 0x45cb58); 1.1.3 needs the symbol addresses (or a GOT shim). Rodata (498,54,140,220) at 0x16fbb0 could not be located (1.2.0 bytes there are zero).

## Struct offsets

- GameClass sub-objects (I, many votes): MenuClass base 0x34460 -> 0x3204c (15 votes); FieldClass 0x350d0 -> 0x32c08 (10); BattleClass 0x44d80 -> 0x40518 (6);
  gfx pointer 0x172f8 -> 0x164dc (19); mode word 0x175f8 -> 0x166dc (6); 0x19fe0 -> 0x190c0 (5); 0x4de00 -> 0x488a4 (12); 0x4e0c8 -> 0x48a58 (5);
  dialog flag 0x4def0 -> 0x48938.
- BattleClass-relative (I): 0x6e20 -> 0x63f8 (13), 0x6de8 -> 0x63c4, 0x7c4c -> 0x7200 (10), 0x6e18 -> 0x63f4, 0x7de8 -> 0x7390 (3).
- FieldClass-relative: 0xf3d8 -> 0xd2bc (11), 0xfbe0 -> 0xd87c, 0xfc08 -> 0xd890 (6).
- MenuClass-relative: 0xbe4 -> 0xb50 (17), 0xbd4 -> 0xb40 (8), 0xc18 -> 0xb74 (7), 0xaf0 -> 0xa5c, 0xc68 -> 0xbc4, 0xc48 -> 0xb94 (4).
- Widget/item fields (class-local votes, I): x,y,w,h = +0x28,+0x2c,+0x30,+0x34 -> +0x1c,+0x20,+0x24,+0x28; fields from +0xa0 up shift by -0x10
  (0xa3->0x93, 0xa4->0x94, 0xa8->0x98, 0xb0->0xa0, 0xb4->0xa4, 0xb8->0xa8). The class offsets used with MenuItem/JobsMenu* are not uniform
  below 0xa0 (pointer members). Each use needs a check.
- Not found: most offsets with no or one vote (Battle formation 0x6cec/0x6cf0, drawer 0x6e38, 0x7fe8-0x7ff0, FieldClass 0xfbe8/0xfbf0, 0x1a130 play time,
  0x4de60, 0x4e0ec region). Candidate functions to read: BattleClass::SetBtlEnemyParam / LoadFormation (formation), GameClass::GetPlayTime (0x1a130),
  FieldClass::FieldSceneInit (button items).
- 64-bit reads: pointers become 4 bytes; all `rd64` of guest pointers become 32-bit reads; the guest struct stride of BTLACT (0x840) is not mapped.

## Layout / data ids

Data-driven, unchanged: layout-record ids (layout.dat byte-identical), widget table ids, map ids, enemy ids in formation lists, sysmsg ids below 559
(`system_message.dat` section 0 has 559 entries in 1.1.3 vs 596; ids 559..595 are the English placeholder "test" and unused by 1.1.3), shop/job/ability ids,
the bsc.dat opcode numbers (byte-identical; the 1.2.0 VM has 17 more switch targets that 1.1.3 lacks).
Code constants (same value, different location): widget ids passed to AddWidget (0x4e24/0x4e25 etc.), the geometry literals (640, 384, 586.0, 480.0,
658.0, 572) and the `0x20000/0x80000/0x10000/0x40000` key bits (keys.c) that MoveMainProcess ORs into App+0x2c: the key bit constants must be read again
in 1.1.3's MoveMainProcess (jaccard 0.47).
What the host needs not change: padui's page logic, settings/overlay UI, upscaler, GL state tracker, audio mixer, the OBB readers.

## Suggested per-version table design

- One header `ver_tables.h` with `struct ver { const char *name; uint32_t pc; ... }` and two instances `V120`, `V113`; the host picks at start-up from the detected package
  (OBB name `main.obb` vs `main.113.<pkg>.obb`, or the library's ELF class).
- Hook points: replace the numeric `addr == 0x...` tests and `CTRLUI_HOOKS` lists by an enum `HP_*` (e.g. `HP_BATTLEMAIN_PANEL_A`, `HP_ENEMY_BASE_STORE`); the table maps
  `HP_*` -> list of guest addresses per version (a hook with two sites in 1.1.3 simply has two entries). The generator emits `rt_hook(c, HP)` instead of the address, so the
  host `switch` stays shared. Where the register contract differs (1.1.3 keeps a value in a stack slot, floats in core registers), each version keeps its own small
  handler registered under the same `HP_*` id.
- Offsets: `struct offs { u32 game_menu, game_field, game_battle, game_gfx, game_mode, ... }` filled per version; `rd64(x)` for guest pointers becomes `rdptr(x)` (4 or 8 bytes).
  Widget fields use a second small struct (`item_x, item_y, ...`).
- Function entries: look up by mangled name at start-up (`image_symbol`) instead of numbers, with the Thumb bit stripped for code.
- Data globals likewise by symbol (`g_myApplet` ...).

## Claims not verified statically

1. The opcode numbers behind the two BattleScriptExec points (the 1.1.3 switch table was not walked).
2. That 0x87300 is entered with x in the register the hook would need (x may have been spilled).
3. All `I` and `I?` struct offsets (statistical alignment, not use-site proofs); the widget-field rule.
4. The 57 `?` mid-function points (ranges only).
5. Whether widescreen press-start (MenuWidget::Update) and the title tap bounds exist in 1.1.3.
6. The AddWidget layout-record parameter numbers versus 1.2.0.
7. Rodata (498,54,140,220) and the 0x7bfd8 help-line table offset.

---
Orchestrator check (12-08): data globals g_myApplet 0x28c808, g_ActivePartyCount 0x28c0e0, g_FiledMiniMapPosition 0x28c0dc match the 1.1.3 ELF symbol table; TSV counts by kind/confidence re-counted and match the report. PARTIAL: 57 patch_mid and 73 struct_off rows still ? / I? (continued by B46).

---

## B46 continuation (2026-12-08, static only, no builds)

New input: the Ghidra output of 1.1.3 plus a Capstone pass with skip-data (B45's own disassembler stopped at literal pools; mine resumes after undecodable words).
Column `evidence` added to the TSV (last column; one line per resolved row).

### New counts (TSV rows; before -> after)

| kind | V | I | ? |
|---|---|---|---|
| fn_entry | 103 -> 103 | 0 | 1 -> 1 |
| patch_at_call / patch_after_call | 39 -> 57 | 33 -> 15 | 0 |
| patch_mid | 3 -> 33 | 6 -> 24 | 57 -> 9 |
| data | 3 | 0 | 2 |
| struct_off | 0 -> 3 | 55 -> 53 (+16 `I?`) | 57 -> 56 |

The nine remaining patch_mid `?`: seven are features absent in 1.1.3 (title icon taps x2, title cloud icon, press-start test, second DrawShopBg panel x3) and two are config-page loops that were re-written.

### How the points were resolved

Each 1.2.0 point was tied to the call it precedes or follows (same callee name in both versions, via the Ghidra thunk names), then the arguments were checked in the
Thumb disassembly by constant (e.g. 0x117/0x22e/0xb7 in the timer, 0x28/0x4c in the money window, 0x58/0x250 in the save rows, 0x296 and 44 in the icon strip, 388/44/252/292
in the world-map frame, 6 in DrawTargetCursor, 24.0/44.0 in SetTouchRect). All 72 at_call / after_call addresses were machine-checked to sit on (or right after) a `bl`, and
for all 33 `I` rows the callee at the matched `bl` is the same function in both versions; 18 of them also have exactly one such call in the function in both versions and became V.

### Corrections to B45

- JobsMenuHolizontalBar / MemberInfoItem width and height are at +0x24 / +0x28 (1.2.0 +0x30 / +0x34); x at +0x1c (BattleMain store). The three-site check holds for x, w, h (rows now V).
  The y field (+0x20) has no independent site yet. The shift of fields from +0xa0 is NOT uniform: 1.2.0 has 8-byte pointers there, 1.1.3 4-byte, so each use needs a check (they stay `I`).
- B45's note that the two title tap bounds and the press-start `IsPointIn(0,0,640,384)` "may exist" is settled: they do not exist in 1.1.3 (no GetPosition call or 572/640 literal in TitleScene,
  one IsPointIn in MenuWidget::Update). The title cloud icon (DrawImage 572,4,64,64) and the second DrawShopBg panel are 1.2.0 additions.
- 1.1.3 draws several panel frames with `MenuClass::DrawEdge(layout id)` where 1.2.0 calls `DrawBorderWindow(rect)`: DrawItem (ids 0x93 / 0x95), DrawJob (0x45 / 0x46), DrawMainMenu.
  The hooks that move the DrawBorderWindow x off screen become "skip this call" in 1.1.3 (the ids are the same as in the 1.2.0 comments).
- The unrolled 1.2.0 save rows (three AddWidget sites) are ONE AddWidget in a six-iteration loop in 1.1.3 (pitch 0x58 in r5, which is also the DrawEdge height): the compact-save hooks need
  the iteration index; the DrawSaveSlot pitch and DrawEdge height hooks collapse into one write of r5 at 0xcbf20.
- B45's "ExecWorldMap has 71 vs 154 calls" is the same function; the one GetStartPosition is at 0xdb97e (V).
- DrawShop's tab-hand DrawCursor sits in a separate function in 1.1.3 (DrawShopTopCursor 0xe05f4).
- SetBtlPlayerCommand's tail AddItem is in a per-item loop in 1.1.3 (fires per item, not once).

### Still unresolved (not done, in priority order)

1. Open item 1: BattleScriptExec opcode numbers via the 1.1.3 switch (the two points stay I from B45).
2. Open item 2: the register state at 0x87300 (x in a register or a spilled slot).
3. Open items 6-8: AddWidget layout-record parameter numbers (1.2.0's 2-arg AddWidget record read), the 0x16fbb0 rodata rect (498,54,140,220), the 0x7bfd8 help-line table.
4. Config-page InitMenuItemCtrl hooks (0x3f84e0, 0x3f876c `?`; 0x3f8538/0x3f8584/0x3f8598/0x3f8824 `I`): 1.1.3 builds the page from a different loop and has no 0x1a8/0x1a9 Control row; re-read the C before porting.
5. The list-position hooks 0x3f82bc / 0x3f8480 (I, AddItem return addresses 0xd2c1c / 0xd2d50): the choice between the three JobsMenuItemListControl::Create sites was by order only.
6. struct_off: 56 `?` and 16 `I?` rows are untouched except the widget x/w/h rows and 0xf; no use-site proof for the GameClass / MenuClass / FieldClass / BattleClass offsets (the old statistical votes stand).
7. DrawMainMenu frame hooks, DrawTitle drawString (0xbe4d2 vs 0xbe708): by position only.

### Per-hook porting note summary

Of the 66 original patch_mid rows: 7 have no 1.1.3 counterpart (feature absent), 2 need a re-read; most of the rest are "set the same argument before the matched bl" (still a Thumb rewrite),
and a part need a body change beyond an address swap: DrawEdge-for-DrawBorderWindow (6, skip the call), loop-collapsed sites (save rows, config rows, SetBtlPlayerCommand arrows),
stack-slot arguments (FillRect 8-arg, DrawEdge height, DrawWindow w/h) and soft-float (SetTouchRect x, DrawTimer y/x scaling). No hook body in the whole file is a pure address swap:
every one reads `x0..x30` / `w` / `s` registers, so all ~130 bodies need a Thumb version (r0-r3 + stack, floats as core registers). Patch points with 4-byte `bl` need the
hook trampoline to preserve lr; the two LR-keyed notes (0x413988 AddItem) compare return addresses with the Thumb bit.

---
Orchestrator check B46 (12-08): TSV recount matches the report; 4 patch_at_call V rows disassembled at their 1.1.3 address: each is a Thumb bl (0x7fb1a, 0x81880, 0x81924, 0x8203e). Struct offsets remain the main open part (56 ?, 16 I?).
