# 1.1.3 look sites, groups Lb2-Lb5 (worker B51, 12-09)

Static only (Capstone Thumb on orig/v1.1.3 libjniproxy.so, ARM64 on orig/lib/arm64-v8a; Ghidra C for names). Nothing run. All 1.1.3 addresses are plain
vaddrs (Thumb bit cleared). Status: complete for Lb2, Lb3, Lb4, Lb5 (every site in docs/V113-LOOK-SITES.md for these groups, plus the step-6a shop border
rows that the hook file has but the list omits).

Conventions for the maps
- "argN" of a call = the N-th argument of the callee in the 1.1.3 AAPCS soft-float ABI: arg0-3 = r0-r3, arg4.. = [sp,#0], [sp,#4], ... at the `bl`.
  1.2.0 counts integer args in w/x and float args separately in s; 1.1.3 counts all in one list. Each row says the exact register / slot, so do not
  re-derive from the number.
- 1.2.0 `cui_hook_argf(c,n)` (float) = the core register / stack word holding the float BITS in 1.1.3 (edit as float, write the bits back).
- Mid-function hooks run BEFORE the listed instruction; "after" rows are the instruction following a `bl`.
- Conf: V = same role and data flow, I = inferred, ABSENT = no such code.
- 9-argument calls: 1.2.0 passes the 9th in [sp]; in 1.1.3 it is [sp,#0x10] (FillRect8, JobsMenuButton ctor). `cui_wr32(sp, v)` in a 1.2.0 case
  becomes a write to [sp,#0x10] there.

Orchestrator check (12-09): Capstone of 0xbe55a..0xbe576 confirms the TOUCH TO START site 0xbe572 (bl GameClass::DrawString 0x10159c, x r3 = 320, y [sp,#0] = 332); GAME 0x172f8 -> 0x164dc agrees with the probe's PTR-OK row. 9 TSV rows applied; the struct ids and g_ActivePartyCount go into cui_eng.h (Worker M).

## Lb2: shops

DrawShopBg 1.2.0 0x407eb0 = 1.1.3 0xe01f8. The 1.1.3 body draws both tabs with ONE loop (r6 = 0xc8 Buy, 0xc9 Sell; r5 = label x = tab x + 0x75, += 0xe7 per
pass; [sp,#0x2c] = MenuClass; [sp,#0x44] = GOT cell, GC = **[sp,#0x44]; the inactive flag r4 is stored to [sp,#0x40]). So each 1.1.3 site below serves
BOTH 1.2.0 sites of its pair; tell the pass apart with r6.

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x408164 | tab frame, Buy (arg2 = -2000) | 0xe03ce | `bl 0x1019dc` (DrawBorderWindow) | arg2 x = **r2** (= r5-0x73, copy also in [sp,#0x30], leave it); loop pass r6 = 0xc8 | V | B47 row 6; r0 GC, r1 gfx, r3 y, [sp+0] w 0xe7; same callee, same args as 1.2.0 `mov w4,#0xe7` |
| 0x408238 | tab frame, Sell | 0xe03ce (same site, pass r6 = 0xc9) | same | same as above | V | one DrawBorderWindow in a loop vs two unrolled calls; setting r2 = -2000 on both passes = both 1.2.0 hooks (both do exactly that) |
| 0x4081c0 | Buy label centring (arg2 x, x8 table) | 0xe0444 (r6 == 0xc8) | `bl 0x10173c` (DrawString) | arg2 x = **r2** (set r2, not r5: r5 is the loop x, `pop {r2}` copy at 0xe0442 precedes); string arg1 = r1; x8 -> table = `*(GC+0x488a4)` (GC = **[sp,#0x44]), Buy string = table[0x320], Sell = table[0x324]; base = x - 117 on pass 0xc8 | V | e0430-e0436 `ldr r1,[GC+0x488a4]; ldr r1,[r1,r6*4]`; 1.2.0 `ldr x1,[x8,#0x640]` = slot 200 x 8 |
| 0x4082a4 | Sell label centring | 0xe0444 (r6 == 0xc9) | same | same; base = x - 348 on this pass (= r5 includes +0xe7: 0x75+0xe7 = 0x15c) | V | B47 row 7; both widths come from table slots 0x320 / 0x324, so read both on either pass (1.1.3 has no x8 at the hook: recompute from GC) |
| 0x4081c4 | inactive slab (w28 = 0) | 0xe0448 (r6 == 0xc8) | `ldr r0,[sp,#0x40]` (then `cmp r0,#1; bne`) | w28 -> **write 0 to [sp,#0x40]** (r0 is loaded from it right after); nothing else reads it before it is rewritten (0xe040c / 0xe041c store r4 each pass) | V | B47 row 8; `cmp r0,#1` = w28 != 0 slab test |
| 0x4082a8 | same, Sell | 0xe0448 (r6 == 0xc9) | same | same | V | same site, second loop pass |
| 0x407d88 | tab hand (arg1 = -2000) | 0xe065c | `bl 0x102e1c` (DrawCursor), in **DrawShopTopCursor 0xe05f4** (a separate function in 1.1.3, DrawShop 1.2.0 inlines it) | arg1 x = **r1** (= r0+4 set at 0xe0648); r0 GC, r2 y, r3 = 0, [sp,#0]/[sp,#4] = style / 0 | V | e0608-e065c: `x = r5 + 0xe7*[this+0x20] + 4` = 1.2.0 `madd w9,[x19,#0x20],0xe7,w22; add w1,w9,#4` |
| 0x408874 | buy row frame (arg2 = -2000) | 0xe094c | `bl 0x1019dc` | arg2 x = **r2** (= [sp,#0x44]); w = [sp+0] = 0x1ec | V | DrawShopItemBuy; same unique DrawBorderWindow call, 0x1ec width literal both |
| 0x409354 | sell row frame | 0xe12d2 | `bl 0x1019dc` | arg2 x = **r2** (= r4, set by `push {r4}; pop {r2}` at 0xe12ca); w = [sp+0] = 0x126 | V | DrawShopItemSeal; same unique call |

Note: padui `shop_tab_row` / `padui_shop_tabs(cb - (base+117), cs - (base+348), wb, ws)` is host side; the base for pass 0xc8 is r2 - 117, for 0xc9 r2 - 348.
String widths: `cui_str_width` is missing on 1.1.3 (cui_eng.h says 0), so the centring needs the 1.1.3 `GetStringWidth` (0x102dfc, `MtxGraphics3D::GetStringWidth(gfx, str)`; GameClass::stringWidth thunk 0x1019c0).

## Lb3: config

Sliders = JobsMenuHolizontalBar::Draw 1.2.0 0x418b50 = 1.1.3 0xed6xx (widget `this` = **r5** throughout; 1.2.0 x20). Widget fields: 1.2.0 +0x30/+0x34 (w/h floats) = +0x24/+0x28, +0xa4 max / +0xa8 value = +0x94 / +0x98, +0xac = +0x9c.

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x418c38 | segments (FillRect, game call off screen) | 0xed7c0 | `bl 0x104a6c` (MtxGraphics3D::FillRect, 9 args) | arg0 gfx **r0** ([sp,#0x48]); arg1 x **r1** (= 2); arg2 y **r2** (= 2); arg3 fillW **r3**; arg4 h **[sp,#0]** (leave: restore `sv[4]` is a no-op); arg5 **[sp,#4]** (0xc8c8ff); arg6 **[sp,#8]** (-1); arg7 **[sp,#0xc]** (0xc8c8ff); the 1.2.0 `[sp]` colour = **[sp,#0x10]** (-1); widget x20 = **r5**: max = [r5+0x94], value = [r5+0x98], W = float [r5+0x24] - 4 | V | ed7a2-ed7bc build exactly these stack words (0x2c-h, 0xc8c8ff, ~0, 0xc8c8ff, ~0); r1 = 2 from `movs r1,#2` at 0xed7b2 |
| 0x418c3c | return site (SLIDER_SEG LR) | 0xed7c4 | `adds r4,#2` | LR value for the FillRect invoke (no regs) | V | instruction after the bl |
| 0x418c74 | thumb icon (argf0 = -2000) | 0xed814 | `bl 0x10746c` (DrawIconEx) | s0 x = **r3** (float bits = [sp,#0x20], i2f of fillW+2); s1 (2.0) = [sp,#0] (0x40000000); id 0xb3 = r2; r0 gfx? = GC (r3 copy), r1 = [sp,#0x48] | V | 1.2.0 `scvtf s0,w21; fmov s1,#2.0; mov w2,#0xb3`; ed7f0 `lsls r4,#0x1e` = 2.0f |
| 0x418ca8 | thumb frame (arg3 = -2000) | 0xed844 | `bl 0x105f7c` (DrawWindowFrame) | arg3 x = **r3** (= [sp,#0x28], the same fillW+2); id 0xab = r2 | V | 1.2.0 `mov w3,w21; mov w2,#0xab` |

InitMenuItemCtrl (config page) 1.2.0 0x3f7c84 = 1.1.3 0xd2a64. B48 mapped these; verified again here against the full disassembly (0xd2d50-0xd3420). Tables are
the same (page start ids [0x1a7, 0x1ab, 0x1b0], yoff [0,0,-65], group start [0,2,7], end [2,6,8]). 1.1.3 `this` (MenuClass) = **[sp,#0x28]** (1.2.0 x26); page = [this+0x28].
Page 0 test = `[[sp,#0x28]+0x28] == 0` (same as the 1.2.0 test; B48's `[sp,#0x1c] == 0x1aa` is equivalent).

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x3f84e0 | label loop id (w21 0x1a8 -> 0x1a9) | 0xd2e80 | `adds r4,#1` | w21 = **r4** (id just built; start-1 on entry); ALSO **r5 += 1** (r5 = id - 0x1b0, source of the 0x1b0 E3 test at 0xd2e82 and of `[sp,#0x4c]` = the 0x1b1/0x1b2 no-frame test at 0xd2ef8): without it later ids see a stale r5. Harmless on page 0 (ids <= 0x1aa) but keep both in step; reg26 this = [sp,#0x28] | I | the hook point is the same loop top, but the id has a twin register (r5) that 1.2.0 derives from w21 each time; 1.2.0 `cmp w21,#0x1b0` = 1.1.3 `adds r2,r5,#1; cmp r2,#0` |
| 0x3f876c | option group start (w8 0 -> 1) | 0xd3338 | `cmp r1,r0` | w8 = **r1** (= [sp,#0x24] group start; loaded at 0xd3336, r0 = [sp,#0x20] end); page test as above (or r0 == 2 and r1 == 0); write r1 only (0xd334c stores it back to [sp,#0x24]) | V | 0xd3334-0xd334c vs 1.2.0 0x3f8758-0x3f876c (`cmp w8,w9; b.hs`); same loop `r1 = start .. end` |
| 0x3f8538 | label y (arg6, id 0x1aa, page 0: -65) | 0xd2ece | `adds r2,r2,r1` | id w21 = **r3** (pushed from r4 at 0xd2ec6; r4 is reused as `mov r4,sp` at 0xd2eca); y = r2 + r1 where **r1 = yoff** ([sp,#0x3c], just loaded 0xd2ecc): subtract 65 from **r1** here (the ctor's arg6 is the stack word [sp,#8] written at 0xd2ed6 = this sum); ctor call 0xd2ef2 `bl 0x10106c` (JobsMenuButton: r0 this, r1 = 7, r2 id, r3 = -1, [sp,#0] str, [sp,#4] x, [sp,#8] y, [sp,#0xc] w, [sp,#0x10] h) | V | y is added at the ctor-argument build in both; B48 traced the same |
| 0x3f8584 | value frame y (arg6) | 0xd2f1e | `adds r0,r0,r2` | id = **[sp,#0x4c]** (r4 saved at 0xd2f14); y base r0 = [sp,#0xec], yoff r2 = [sp,#0x3c] (0xd2f1c): subtract 65 from **r2** when id == 0x1aa and page 0; stores to [r3,#8] = arg6 of the ctor at 0xd2f3c | V | frame ctor `JobsMenuButton(7, id, -1, 0 ...)` 1.2.0 0x3f8598 = 0xd2f3c |
| 0x3f8598 | value frame ctor (LR site) | 0xd2f3c | `bl 0x10106c` | none (return-site address 0xd2f40 only) | V | same ctor, after operator new 0xb0 at 0xd2f00 |
| 0x3f8824 | option button y (arg6, ids 0x1b7 / 0x1b8: -65) | 0xd33ac | `adds r2,r2,r1` | id w21 = **r4** (loop var of the group loop); yoff = **r1** ([sp,#0x3c], loaded 0xd33aa); subtract 65 from r1; ctor 0xd33c6 (`movs r1,#6; r2 = r4 id; r3 = -1`, y = [sp,#8]) | V | 1.2.0 `add w6,w8,w25` before `mov w1,#6` ctor |

## Lb4: battle

BattleClass BC = GC + 0x40518 (r0 `this` in BattleClass methods). Struct ids: see the table at the end. Floats are bits in core regs.

### Entry hooks (rt_ctrlui: `item = arg0` must be non-zero; arg1 = gfx)

| 1.2.0 | case | 1.1.3 (Thumb entry = +1) | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x37ba38 | MtxSpriteManager::Draw | 0x79a60 | `push {r4-r7,lr}` | arg0 manager = **r0** (`ldr r5,[r0]` list head), arg1 gfx = **r1** (saved to r4 / [sp,#0x24]) | V | Ghidra drops `this` in the sig, but 0x79a6c `ldr r5,[r0]` and callers (0x7fbdc: r0 = manager, r1 = r4 gfx) prove it |
| 0x3776b8 | MtxParticleManager::Draw | 0x76ee4 | `push {r4,r5,r7,lr}` | arg0 = **r0**, arg1 = **r1** | V | 0x76eec `ldr r5,[r0]` loop over nodes, `bl 0x1008ec` with r1 = gfx |
| 0x386f3c | BattleClass::StatusDispDraw | 0x8103c | `push {r4-r7,lr}` | arg0 BC = **r0**, arg1 gfx = **r1** ([sp,#0x3c]) | V | 0x81042 `str r1,[sp,#0x3c]`; caller 0x7fbee r1 = r4 gfx |
| 0x3f3a04 | GameClass::DrawBtlIconAnime | 0xcf104 | `push {r4-r7,lr}` | arg0 GC = **r0**, arg1 gfx = **r1** (unused by the body in both versions; callers pass the real gfx: 0x8183a, r1 = [sp,#0x18]) | V | arg shape (this, gfx, i, i, float, float, i, i): 1.1.3 floats are r3 / [sp+0] etc., not needed by the hook |
| 0x397850 | BattleClass::DrawTargetCursor | 0x8ee4c | `push {r4-r7,lr}` | arg0 BC = **r0**; gfx is NOT an arg: `*(GC + GAME_172F8)` = **`*(GC + 0x164dc)`** (GC = BC - 0x40518) | V | GAME_172F8 = 0x164dc proven by DrawShopBg 0xe03aa (`ldr r1,[GC,#0x164dc]` as DrawBorderWindow's gfx) vs 1.2.0 0x408228 (`ldr x1,[x0,0x172f8]`) and GameClass::drawString (0x9ecd4 / 1.2.0 0x3ad5xx both set the colour inside that object) |

### Unconditional (epilogues, around DrawBtlBg)

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x388648 | DrawPlayerParamWindow epilogue (pop translate) | 0x82606 | `add sp,#0x9c` (then stack-check, `pop {r4-r7,pc}` at 0x82608) | no registers read; uses the host global gfx | V | single return of 0x81fc0..0x8262c (scan: only `pop {..pc}` at 0x82608) |
| 0x387bbc | TargetMode epilogue | 0x81b9e | `pop {r4-r7,pc}` (sp already restored by `add sp,#0x6c` at 0x81b9c) | none; a call from this hook must leave r4-r7 and lr intact | V | single `pop pc` in 0x81858..0x81ba0 |
| 0x385278 | BattleDraw: before `bl DrawBtlBg` | 0x7fb1a | `bl 0x1015cc` (DrawBtlBg) | arg1 gfx = **r1** (= r4); r0 = BC (r5) | V | BattleDraw 0x7faf4; r1 pushed from r4 at 0x7fb16 |
| 0x38527c | after DrawBtlBg | 0x7fb1e | `push {r4}` | none (host global) | V | the next instruction |
| 0x3886a0 | after enemy DrawWindow | 0x82664 | `ldr r0,[r4]` | none | V | after `bl 0x10158c` at 0x82660 |
| 0x3880c4 | member rows DrawBorderWindow arg4 = pw-6 | 0x820f2 | `bl 0x1019dc` (DrawBorderWindow) | arg4 w = **[sp,#0]** (0x1d2 = 466 stored at 0x820da); x (arg2) = r2 = 0xaa (170) | V | 1.2.0 `mov w4,...` w literal 466; 1.1.3 `movs r5,#0xe9; lsls r5,#1` |

### Band

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x387f48 | DrawPlayerParamWindow entry: push translate | 0x81fc0 (entry, Thumb 0x81fc1) | `push {r4-r7,lr}` | arg1 gfx = **r1** | V | r1 = gfx at entry (the 0x81fc0 prologue keeps it); same as the TSV row (not re-disassembled) |
| 0x38778c | DrawPlayerParamWindowTargetMode entry | 0x81858 | `push {r4-r7,lr}` | arg1 gfx = **r1** ([sp,#0x68]) | V | 0x8185e `str r1,[sp,#0x68]` |
| 0x3877dc | TargetMode DrawWindow (arg2 = 0, arg4 = pw) | 0x81880 | `bl 0x10158c` (DrawWindow) | arg2 x = **r2** (= 0); arg3 y = r3 (0x113); arg4 w = **[sp,#0]** (0x280 at 0x81876); h [sp,#4] = 0x6d | V | same 0x113 / 0x6d / 0xa0 literals |
| 0x387898 | TargetMode rows DrawBorderWindow (arg4 = pw-6) | 0x81924 | `bl 0x1019dc` | arg4 w = **[sp,#0]** (0x27a = 634, store at 0x81916); x r2 = 2 | V | 1.2.0 w 0x27a |
| 0x387ffc | party DrawWindow (arg2 = 168, arg4 = pw) | 0x8203e | `bl 0x10158c` | arg2 x = **r2** (0xa8 set at 0x82036); arg4 w = **[sp,#0]** (0x1d8 = 472 at 0x82030) | V | literals 168 / 472 / 275 / 109 |
| 0x38869c | enemy DrawWindow (arg2 el, arg3 BAND_Y, arg4 ew) | 0x82660 | `bl 0x10158c` | arg2 x = **r2**; arg3 y = **r3** (0x113 via literal at 0x82658); arg4 w = **[sp,#0]** (0xa8 stored at 0x82650) | V | DrawEnemyParamWindow 0x8262c |
| 0x388700 | enemy name DrawString (arg1 str, arg2 x = el+6, arg3 y - BAND_UP) | 0x826a4 | `bl 0x10173c` (DrawString) | arg1 str = **r1**; arg2 x = **r2** (= 6); arg3 y = **r3**; anchor [sp,#0] = 9. NOTE r6 holds the ORIGINAL y (pushed at 0x826a0) and feeds the count call: do not change r6 | V | loop 0x82678-0x826cc; y = r5 + 0x181 (r5 = -0x69 + 0x15*k) |
| 0x388724 | enemy count DrawValueString (arg2 x, arg3 y, arg4 = 9) | 0x826c0 | `bl 0x10175c` (DrawValueString) | value = **r1** (from `[r4,#4]` at 0x826a8, untouched); arg2 x = **r2** (0xa2); arg3 y = **r3** (= r6, original y); arg4 anchor = **[sp,#0]** (0xc -> 9) | V | calls as in 1.2.0, `movs r2,#0xa2` |
| 0x394034 | SetBtlPlayerCommand after name-pill AddItem | 0x8beb0 | `movs r0,#0xa0` | x19 BC = **[sp,#0x18]**; x21 pill = **r4**; menu widget (x20) = [sp,#0x20]; command list = [BC+0x6418] (= [sp,#0x1c]); writes pill +0x1c/+0x20/+0x24/+0x28 (ITEM_28..34) | V | pill built at 0x8be68-0x8bea2: new 0xb0, ctor(3, 7, -1, who+8, 0x1f4, 8, 0x88, 0x28), AddItem at 0x8beac (r4 callee-saved) |
| 0x3940c4 | tail AddItem of the R arrow (L already added) | 0x8bf14 | `bl 0x10108c` (AddItem), in the 2-pass loop 0x8bf04-0x8bf1e | BC = **[sp,#0x18]**, widget = r5 ([sp,#0x20]), item = **r1**: run only when r1 == `*(BC+0x6420)` (2nd pass, r6 == -4); L = `*(BC+0x641c)`, R = `*(BC+0x6420)` | I | 1.1.3 adds both arrows in one loop (1.2.0: L at 0x394094, R by tail call); x19 reload: 1.2.0 reads x19 AFTER its epilogue restored it (works only because the single caller keeps `this` in x19), 1.1.3 has a real slot |
| 0x38555c | after TargetMode returns: draw the enemy window | 0x7fd3e | `b 0x7fd78` | x20 BC = **r5**, x19 gfx = **r4** (callee-saved, untouched by the call at 0x7fd3a); invoke DrawEnemyParamWindow 0x8262c: r0 = r5, r1 = r4 | V | 0x7fd28 `ldrb [r5,#0x7200]` = target-mode flag (1.2.0 `[BC+0x7c4c]`), then `bl TargetMode` at 0x7fd3a |
| 0x3f50b8 | docked list: up arrow DrawIcon | 0xd0794 | `bl 0x1015ac` (DrawIcon) | list x20 = **[sp,#0x54]** (also r6 - 0x48 here); argf0 x = **r3** (float bits); arg2 y = **r2** (low bit = blink phase, same data: `r1+6`); id 0xa = [sp,#4]; s1 (0.0) = [sp,#0] | V | d0742 `adds r6,#0x48`, d0754 `adds r5,r1,#6`, r3 = width*0.5 via 0xff1fc |
| 0x3f5118 | docked list: down arrow DrawIcon | 0xd07f4 | `bl 0x1015ac` | list = **[sp,#0x54]** (r6 is clobbered = 0x22 here); x = **r3**; y = **r2** (= r1+4, `& 1` phase); id 0x22 | V | same structure, second `if` |
| 0x388368 | gauge frame DrawIcon (argf0 -= pad) | 0x8234a | `bl 0x1015ac` | argf0 x = **r3** (float bits, literal 0x43d30000 = 422 at 0x82342); id 0x88 = r2; y = [sp,#0] | V | literal 0x43d30000 both |
| 0x3884e4 | gauge fill FillRect (arg1 -= pad) | 0x824c6 | `bl 0x10157c` (GameClass::FillRect, 5 args) | arg1 x = **r1** (= [sp,#0x94] + 0x1a6) | V | callee GameClass::FillRect(this,x,y,w,h) |
| 0x388520 | gauge fill 2 | 0x824f8 | `bl 0x10157c` | arg1 x = **r1** | V | |
| 0x3885bc | gauge fill 3 | 0x82578 | `bl 0x10157c` | arg1 x = **r1** (= [sp,#0x94] + [sp,#0x2c]) | V | |
| 0x388614 | gauge fill 4 | 0x825c8 | `bl 0x10157c` | arg1 x = **r1** | V | |
| 0x3971e8 | InitTargetCursor after AddItem(list) | 0x8e944 | `movs r0,#0xd3` | x21 list = **r5** (restored at 0x8e92e, passed as r1 of AddItem at 0x8e940); menu `[sp+0x20]` = **[sp,#0x30]** (the AddItem r0); BC = [sp,#0x2c] / r6 at entry; who = `*(BC+0x63f8)`, who+8 string; pill ctor as at 0x8beb0 (new size **0xb0**, ctor 0x10106c, AddItem 0x10108c, new 0x10012c, 9 args: [sp,#0x10] = h) | V | 0x8e71c `str r4,[sp,#0x30]` widget; 0x8e93a-0x8e940 `AddItem(widget,[sp,#0x1c]->r5)` |
| 0x37f984 | SetTouchRect entry | 0x7be7e | `push {r4-r7,lr}` | argf0..3 (x,y,w,h) = **r1, r2, r3, [sp,#0]** (float bits at ENTRY: before the push the slots are [sp,#0]=h, [sp,#4]=prio); r0 = panel; write x -> r1, w -> r3 | V | WIDESCREEN E21; body stores r1/r2/r3, [sp,#0x14]/[sp,#0x18] after the 5-reg push |
| 0x3c5854 | MoveMessageSelect after Update | 0xaee8e (TSV) | `ldr r0,[r6,#0x24]` | x20 list widget = **r6** (`*(FieldClass+0xd88c)`) | V | re-read: 0xaee84 `ldr r6,[r4,#0xd88c]`, 0xaee8a `bl Update` (pre-mapped by B49) |
| 0x3d8c70 | MainDraw after DialogDraw | 0xbc0b6 (TSV) | (pre-mapped, B49) | none read by padui_hand_draw beyond the guest state | V | not re-checked; TSV row |

## Lb5: title + name entry

| 1.2.0 | case | 1.1.3 | instruction | register / slot map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x3dbe7c | cloud icon DrawImage (argf0 = -1000) | ABSENT | - | - | ABSENT | no 0x440f0000 (572.0) literal in TitleSceneDraw 0xbe244-0xbe760 (its literal pool: 0x41c00000, 0x43b90000, 0x43d30000...); B47 rows 1-3; 1.2.0 DrawImage(572,4,64,64) is new |
| 0x3dbd20 | "TOUCH TO START" drawString (arg3 y = -2000) | **0xbe572** (NOT 0xbe4d2) | `bl 0x10159c` (GameClass::DrawString, variant (this, 5, str, x, y, 0x12)) | y = **[sp,#0]** (0x14c, built at 0xbe564-0xbe568); x = **r3** (0x140); string r2 = `*(table + 0x98)` (message 38); r1 = 5 (anchor); [sp,#4] = 0x12. Set [sp,#0] = -2000 | V | guard chain identical: `state == 1` (0xbe526), `counter % 0x1e <= 0x13` (0xbe534-0xbe53a, counter = GC+0x16640), message 38 (`0x98`/4 vs 1.2.0 `0x130`/8), colour -1, x 320, y 332. The TSV's 0xbe4d2 is the progress caption at y = 0x172 (1.2.0 C line `drawString(...,0x172 - (h>>1))`, message 37), which 1.2.0 does not hook |
| 0x40a310 | tap hint DrawStringMultiLine (arg3 y = -2000) | 0xe1de8 | `bl 0x106ecc` (DrawStringMultiLine) | arg3 y = **r3** (= r0 + [sp,#0x14], at 0xe1de0); x = r2; str r1 = `*(table + 0x8c)` (message 35, 1.2.0 `+0x118`/8); [sp,#0] = 0x11, [sp,#4] = w (r4) | V | same message id 35, anchor 0x11 |
| 0x401d8c | NameInputFunc state 0: fake tap (w8 = 1) | 0xdb424 | `cmp r0,#0` | w8 = **r0** (the `ldrb r0,[r0,#0x10]` of GetTouchInfo() at 0xdb422); write 1; `StartInput` path = 0xdb428-0xdb45c (new 0x1c, ctor, `bl 0x106cac` with r1 = this+0x5b0, r2 = 6) | V | 0xdb41e `bl GetTouchInfo`; B48 createEditText(String,6) |

Other touch-only things on the 1.1.3 title (checked 0xbe244-0xbe760 and TitleScene 0xbd880): none besides the blinking "TOUCH TO START" text (hook 0xbe572,
hide it in controller mode). The tap-to-start test is absent (B47), the title menu is a MenuWidget (Update at 0xbd9a0 / 0xbda9e, pad-driven by the
existing hand), the state-0x3e9 debug window ("DrawWindow(4,0,0x278,0x38)", string at (12,8), DrawImageUV at 623) exists in both versions and is not touch-only. The animated hand at
the title menu (state 0x7d0: `DrawCursor` at -16, 0xbe610) is in both versions; it is the game's own hand, not a touch hint.

## CUI_UNK struct ids used by these cases (1.1.3 values)

| id (1.2.0) | 1.1.3 | conf | evidence |
|---|---|---|---|
| CUI_GAME_172F8 (0x172f8, the gfx) | **0x164dc** | V | DrawBorderWindow's mtx argument `[GC+0x164dc]` in DrawShopBg / DrawShopItemBuy / DrawCursor 0xc2b60 (`ldr r1,=0x164dc; ldr r4,[r5,r1]`), drawString 0x9ecd4 |
| CUI_BATTLE_6E38 (drawer widget) | 0x640c | V | B47 row 52 |
| CUI_BATTLE_6E50 (command list) | 0x6418 | V | SetBtlPlayerCommand 0x8bd6a `ldr r5,[r6,#0x6418]`; its children +0xa0 / +0xb4 |
| CUI_BATTLE_6E58 / 6E60 (L / R arrows) | 0x641c / 0x6420 | V | 0x8bef0-0x8befa stores (L built first with x 0x1f6, R with 0x27a) |
| CUI_BATTLE_7C4C (target mode) | 0x7200 | V | B48 item 6; BattleDraw 0x7fd28 `ldrb [r5,#0x7200]` picks TargetMode vs the two windows |
| CUI_WHO_8 | 0x8 | V | SetBtlPlayerCommand 0x8be72-0x8be76 `ldr r0,[[sp,#0x14]]; ldr r0,[r0,#8]` (who = `[BC+0x63f8]`) |
| CUI_SHOPBG_640 / 648 | 0x320 / 0x324 (in `*(GC+0x488a4)`, the string table; slots 200 / 201 x 4) | V | DrawShopBg 0xe0430-0xe0436 |
| CUI_ITEM_D8 / DC (list half cell) | 0xc0 / 0xc4 | I | B47 rows 32-35 (D0/D4 = 0xb8/0xbc are V; Draw uses +0xc0/+0xc4 at 0xd00e4-0xd00ee) |
| CUI_IMG_ACTIVEPARTY_GOT (g_ActivePartyCount) | GOT slot **0x289750**, variable at **0x28c0e0** | V | readelf: R_ARM_GLOB_DAT 0x289750 -> g_ActivePartyCount (0x28c0e0); used by TargetMode's loop at 0x81b90 (`ldr r0,[sp,#0x2c]` from the lit at 0x818b6); needed by dock_rows (the band) |
| CUI_CAP_8 | not in my groups (DrawScrollBar, B50) | - | |

Host functions seen at these sites (for CUI_HF_*): new 0x10012c, JobsMenuButton ctor 0x10106c, AddItem 0x10108c, FillRect(9) 0x104a6c, DrawWindow 0x10158c, DrawEnemyParamWindow 0x8262d (Thumb entry), DrawBorderWindow 0x1019dc, DrawIcon 0x1015ac, DrawIconEx 0x10746c, DrawWindowFrame 0x105f7c.

## Runtime checks for Worker M

1. Shop (Buy tab, then Sell): log r6, r2, r1 string, `[sp,#0x40]` at 0xe0444 / 0xe0448: expect r6 0xc8 then 0xc9, r2 = tab x + 0x75 (+0xe7), `[sp,#0x40]` = 1 for the inactive tab; strings at `*(GC+0x488a4)+0x320 / +0x324` read "Buy" / "Sell".
2. 0xe0448: after writing 0 to `[sp,#0x40]` the dark slab must be gone and nothing else changes (colour of the inactive label stays dim: it comes from r1 computed earlier).
3. Config page 0 (controller mode): at 0xd2e80 log r4 / r5 each iteration (expect r4 0x1a7, 0x1a8, then 0x1a9 forced, r5 = r4 - 0x1b0); at 0xd2ece the id r3 = 0x1aa row must lose 65 in y; 0xd3338 r1 = 0 -> 1; 0xd33ac r4 = 0x1b7 / 0x1b8 moved up. Check the page-1 / page-2 rows are untouched.
4. Slider: at 0xed7c0 dump r0-r3 and [sp,#0..0x10] (expect r1 = r2 = 2, [sp,#4]/[sp,#0xc] = 0x00c8c8ff); after the 10 segment calls the game's own call must be off screen (r1 = -2000). 0xed814: r3 float = fillW + 2.
5. Battle: `*(GC+0x164dc)` must equal the r1 that DrawBtlBg gets at 0x7fb1a (same gfx); check the entry hooks 0x79a60 / 0x76ee4 / 0x8103c / 0xcf104 see r1 == that gfx.
6. Band: 0x8beb0 r4 = the name pill and `[sp,#0x18]` = BC; 0x8bf14 runs twice per command build, hook only the pass with r1 == `*(BC+0x6420)`; 0x8e944 r5 = the list item AddItem just added (log it; dock_list takes it as is, it need not equal `*(BC+0x6418)`); `[sp,#0x30]` = the menu widget (`BC+0x6428 + (who+0x458+3)*0x34`).
7. 0x82664 / 0x82606 / 0x81b9e: translate push at entry and pop at epilogue must balance for both windows and the TargetMode window (add a counter log).
8. `g_ActivePartyCount` (0x28c0e0): value 1..5 in battle (dock_rows reads it); decide GOT-slot vs direct read in `cui_img113[7]` (the loader may or may not apply R_ARM_GLOB_DAT).
9. Title: at 0xbe572 print the string (r2) and `[sp,#0]` = 0x14c; confirm it reads "TOUCH TO START" in the 1.1.3 data (message 38) and that -2000 removes it while 0xbe4d2 (progress caption, y 0x172) stays. Name entry: 0xdb424 with r0 forced to 1 opens the editor once.

## Ready-to-apply TSV changes (symbol, new v113, confidence)

```
GameClass::TitleSceneDraw(MtxGraphics3D*)+0x42c	0xbe572 (bl DrawString, y = [sp,#0]; NOT 0xbe4d2 = progress caption)	V
MenuClass::DrawShopBg(MtxGraphics3D*)+0x2b4	0xe03ce (loop pass r6==0xc8, r2)	V
MenuClass::InitMenuItemCtrl(int)+0x85c	0xd2e80 (r4 id; also r5 += 1)	I
MenuClass::InitMenuItemCtrl(int)+0x8b4	0xd2ece (r3 id, r1 yoff -= 65)	V
MenuClass::InitMenuItemCtrl(int)+0x900	0xd2f1e (id [sp,#0x4c], r2 yoff -= 65)	V
MenuClass::InitMenuItemCtrl(int)+0x914	0xd2f3c (ctor of the value frame)	V
MenuClass::InitMenuItemCtrl(int)+0xae8	0xd3338 (r1 group start 0 -> 1)	V
MenuClass::InitMenuItemCtrl(int)+0xba0	0xd33ac (r4 id, r1 yoff -= 65)	V
BattleClass::SetBtlPlayerCommand()+0x228	0x8bf14 (2nd pass only: r1 == *(BC+0x6420); BC = [sp,#0x18])	I
struct GAME 0x172f8	0x164dc	V
struct BATTLE 0x6e38	0x640c	V
struct BATTLE 0x6e50	0x6418	V
struct BATTLE 0x6e58	0x641c	V
struct BATTLE 0x6e60	0x6420	V
struct BATTLE 0x7c4c	0x7200	V
struct WHO 0x8	0x8	V
struct SHOPBG 0x640	0x320	V
struct SHOPBG 0x648	0x324	V
struct ITEM 0xd8	0xc0	I
struct ITEM 0xdc	0xc4	I
g_ActivePartyCount (CUI_IMG_ACTIVEPARTY_GOT)	0x289750 (GOT slot; variable 0x28c0e0)	V
```
The other Lb2-Lb5 rows in v113-hookmap.tsv already hold the addresses above; only their confidence/notes change (the 0x408164 / 0x4081c0 / 0x408238 / 0x4082a4 pairs: one loop site, tell passes apart by r6).
