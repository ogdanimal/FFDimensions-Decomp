# 1.1.3 open rows, answers (worker B47, 12-09) -- PARTIAL

Static reading only (Ghidra C of both libs, literal-pool constants resolved from the .so, Capstone on the Thumb code for the jump-table cases).
V = the same access seen in both versions, I = inferred, ABSENT = not in 1.1.3. All 1.1.3 values are hex offsets from the object named, or Thumb
addresses with the Thumb bit cleared (add 1 for a function pointer). 1.1.3 file address = vaddr for code.
Orchestrator check (12-09): rows 66 (GetLayoutDataParam literal DAT_000d7c78 -> 0x488dc) and 50 (InitAppearEnemy literals -> 0x6304 / 0x6308)
re-read from the .so: confirmed. NOTE: the 1.1.3 Ghidra project labels literal-pool DAT_ addresses at vaddr + 0x10000 (read DAT_000d7c78 at vaddr
0xc7c78); function addresses in functions.tsv are plain vaddrs. TSV change list below applied to v113-hookmap.tsv by the orchestrator.
Not done (left open, see the end): rows 4, 5 (InitMenuItemCtrl config-page loop points). Everything else has an answer.

Useful object maps derived on the way (1.2.0 -> 1.1.3):
- MenuItem: vptr 0->0; id +8 -> +4; +0xc/+0xd bytes -> +8/+9; +0xf -> +0xb; +0x10 -> +0xc; +0x12 -> +0xe; +0x14/+0x15 -> +0x10/+0x11; mode +0x18 -> +0x14;
  x,y,w,h +0x28..0x34 -> +0x1c..0x28; orig w,h +0x48/+0x4c -> +0x3c/+0x40; scroll +0x50/+0x54 -> +0x44/+0x48; finger/touch fields shift 0xc;
  text ptr +0x78 -> +0x6c; font +0x80 -> +0x70; JobsMenuButton type +0xa4 -> +0x94. (Evidence: MenuItem::Initialize/MenuItem::SetText/JobsMenuButton::SetParam, 1.2.0 0x411d44 / 1.1.3 0xe81c0.)
- JobsMenuListControl (extends MenuItem): cols +0xa8 -> +0x98; rows +0xa4 -> +0x94; header flag +0xb8 -> +0xa8; count +0xc0 -> +0xb0; row array +0xc8 -> +0xb4
  (record stride 0x18 -> 0x14, string ptr +8 -> +8); cell w +0xd0 -> +0xb8; cell h +0xd4 -> +0xbc; half w +0xd8 -> +0xc0; half h +0xdc -> +0xc4;
  selection +0xf8 -> +0xe0; hand test +0xb1 -> +0xa1. (JobsMenuListControl::Initialize/Create/CalcTouchIndex/Draw.)
- MenuWidget: pressed byte +0x18 -> +0xc; list head +0x20 -> +0x10 (node: next +0, item +0x10 -> +8); result fields +0x40/+0x44/+0x48 -> +0x24/+0x28/+0x2c (MenuWidget::Update 0xe90ec).
- MenuClass: everything below ~0x300 unchanged (+0xc prev mode, +0x10 mode, +0x14 next mode, +0x20, +0x24, +0x28, +0x38 member, +0x40 state, +0x44, +0x2bc, +0x2cc, +0x300).
  Above: table +0x8a4 -> +0x810, help +0x88c/+0x890/+0x894 -> +0x7f8/+0x7fc/+0x800, world map +0xc58..0xc6c -> +0xba4..0xbb8, last button +0xba8 -> +0xb14, scroll +0xbe4 -> +0xb50.
- BattleClass base GC+0x40518. BTLACT array: base BattleClass+0x180 (1.2.0 +0x1a8), stride 0x780 (1.2.0 0x840).

## PRIORITY rows (asked by the orchestrator 12-09, M's blockers)

| # | 1.1.3 answer | conf | evidence |
|---|---|---|---|
| 66 | `GameClass+0x488dc` (GetLayoutDataParam table pointer) | V | GameClass::GetLayoutDataParam 1.2.0 0x3e8c44: `*(this+0x4de60)`, count = BE16 at table[0], 14-byte records from table+2, `<= param_1` bound check; 1.1.3 0xc7bd8: `*(this + 0x488dc)`, same BE16 count, same `id*0xe` stride, same byte positions (x = bytes +5/+6, y +7/+8, w +0xb/+0xc, h +0xd/+0xe). Record layout identical; 1.1.3 reads params 1..3 as high byte at +3/+5/+7 plus low byte at +4/+6/+8. So the host formula `tab + 14*id + 5` (BE s16 x) holds unchanged, with tab = `*(GameClass+0x488dc)` (the pointer is 4 bytes in 1.1.3, read it as a 32-bit guest address). |
| 66b | layout.dat record ids: SAME | V | V113-B44.md (data diff): `layout.dat` is byte-identical in both OBBs (checked again here: orig/obb/layout.dat 7814 bytes, count BE16 0x01d3 = 467 records, same file in both). So record ids 0x24..0x31, 0x33..0x3c, 0x93, 0x151.., 0x19a etc. mean the same menus; the code callers pass the same ids (AddWidget(0x4e24..), DrawLayoutData(0x151..0x157) in DrawShopBg both versions). |
| 14 / 16 | NOT the 0xd / 0x12 offsets: the DrawTimer "timer struct" is the **FieldClass `this`** itself: flags byte at `FieldClass+0`, counter at `FieldClass+8` (same offsets as 1.2.0) | V | FieldClass::DrawTimer 1.2.0 0x3ca5e8: `if (((byte)*this >> 1 & 1) == 0) return;` (bit1 = shown, bit0 = ?, bit3 = pop-up), `uVar8 = *(uint*)(this + 8)` (counter 0..14); 1.1.3 0xb20b0: `if (((byte)*this & 2) == 0) return;`, `(byte)FVar1 & 1`, `& 8`, `uVar8 = *(uint*)(this + 8)`, same thresholds (<5, <10, 0x52, 0xb7, 0x117, 0x16e, 0x22e, 0x280). In the 1.2.0 hook `t = x20` is the FieldClass. So P11 needs no new offset: `t` = the FieldClass pointer (1.1.3 hook: r5 per WIDESCREEN notes, i.e. `this`), `rd32(t) & 0xff` and `rd32(t+8)` unchanged. 1.1.3 window x: the variable that becomes 0x22e (558) / 0x117..: `iVar7` (= the x passed to DrawWindow later), as the 1.1.3 C shows (`iVar7 = 0x22e` default, `(0x280 - w)/2` for the pop-up). Rows 14 (0xd) and 16 (0x12) themselves are MenuItem bytes (see below), not timer fields. |
| 17 | enemy flag `BTLACT+0x10` (1.2.0 +0x14) | V | SetBtlEnemyParam: 1.2.0 0x39b4b8 `*(int*)(param_1+0x14) = 1` right after `*param_1 = 1` and BTLACT::Init; 1.1.3 0x91758: `*(int*)(param_1 + 0x10) = 1` at the same place. Also AddMenuQueue both: `param_1+0x14 != 1` / `param_1+0x10 != 1`. |
| (BTLACT array) | base `BattleClass+0x180`, stride `0x780`; `+0` = active byte | V | CheckEscape 1.1.3 CheckEscape 0x7ffd4: `this[local*0x780 + 0x180]` active test and `SetChrWaitAnim(this, this+0x180+i*0x780)`; 1.2.0 CheckEscape/InitBtl code: `this[i*0x840 + 0x1a8]` active test. (BattleClass+0x180 = GC+0x40518+0x180.) With BTLACT enemy base position: `BTLACT+0x5ec` x, `+0x5f0` y (1.2.0 +0x63c/+0x640): SetBtlEnemyParam 1.1.3 `*(int*)(param_1+0x5ec)=param_3; *(int*)(param_1+0x5f0)=param_4` = 1.2.0 `+0x63c/+0x640`. So enhance.c's `base+0x1a8+i*0x840 .. +0x14==1 .. +0x63c` becomes `BC+0x180+i*0x780 .. +0x10==1 .. +0x5ec`. The 16-entry count was not re-checked (1.1.3 loops use the party count / 8 enemies); check at runtime. |
| 50 | CONFIRMED: formation count `BattleClass+0x6304`, rows `BattleClass+0x6308`, stride 0x10 (id, x, y, flags) | V | InitAppearEnemy 1.1.3 0x7de2c: `*(this+0x6304) = 0; memset(this+0x6308, 0xff, 0x80)` (8 x 16); 1.2.0 `+0x6cec = 0; +0x6cf0..` same 0x80 bytes. LoadFormation 1.1.3 `*(this + n*0x10 + 0x6308)` = 1.2.0 `n*0x10 + 0x6cf0`; entries +0 id, +4 x, +8 y, +0xc flags in both. |
| 1, 2, 3 | ABSENT | V | 1.1.3 GameClass::TitleScene (0xbd880) has no `MtxTouchPanel::GetPosition`, no 572/640 literal (only GetTouchInfo()+4 presses); TitleSceneDraw (0xbe244) has FillRect(0,0,0x280,0x180) and DrawImageUV only, no DrawImage(572,4,64,64). 1.2.0 TitleSceneDraw has `DrawImage(...,572.0,4.0,64.0,64.0,...)` and TitleScene `572.0 < x < 640.0`. |
| 9 | ABSENT | V | 1.1.3 MenuWidget::Update (0xe90ec): the touch-down branch has one `vector2::IsPointIn` (the item rect with margin, via __addsf3 of +0x24/+0x28/+0x2c/+0x30 fields); no `GetPosition + IsPointIn(0,0,640,384)`. In 1.2.0 (0x4134a4) that second test (`uVar5 = IsPointIn(&touch,0.0,0.0,640.0,384.0)`, ANDed with the item test) is new. The press may already start anywhere in 1.1.3. |

## Rows 1-12 (patch_mid / data / fn_entry)

| # | 1.1.3 answer | conf | evidence |
|---|---|---|---|
| 1,2,3 | ABSENT (above) | V | |
| 4, 5 | still open | - | InitMenuItemCtrl 0xd2a64 (1.2.0 0x3f7c84): config-page label loop not located yet |
| 6 | NOT absent: the same site as 0x408164: `bl DrawBorderWindow` at **0xe03ce**, executed on the 2nd loop iteration (r6 == 0xc9, Sell tab) | V | 1.1.3 DrawShopBg (0xe01f8) draws the two tabs with a `do { .. } while` loop (iVar12 = 200, 201; x += 0xe7), 1.2.0 (0x407eb0) unrolls it into two calls. Hook must tell the iteration apart: r6 (0xc8 / 0xc9) is the loop counter; border x arg is in r2 (= r5 - 0x73), also in [sp,#0x30]. |
| 7 | **0xe0444** (`bl DrawString`), 2nd iteration | V | label x = r2 = r5 (r5 = tab x + 0x75; Sell: +0xe7 more = 1.2.0's +0x15c); r6 = 0xc8 Buy / 0xc9 Sell; text index r6*4 into the table at GC+0x488a4+... (1.2.0 `+0x640`/`+0x648` of GC+0x4de00 table, i.e. string slots 200/201). |
| 8 | **0xe0448** (the `ldr r0,[sp,#0x40]; cmp r0,#1; bne` right after the DrawString), 2nd iteration | V | the "inactive tab" flag (w28 in 1.2.0) is the stack slot `[sp,#0x40]` (= r4 stored at 0xe040c/0xe041c); to force "not inactive" write 0 to `[sp,#0x40]` at 0xe0448. |
| 9 | ABSENT | V | above |
| 10 | no wrapper: the 1.2.0 `f_380768` is simply `GetRand()` (calls rand). 1.1.3 equivalent: `GetRand()` at **0x7c93c** (calls `lrand48`; a second `GetRand(int)` at 0x7c96c = same modulo, not used by GameClass::Rand). The clean hook is `GameClass::Rand` (**0xca628**) itself: n is in r4 (`push r1; pop r4` at 0xca62c), the raw value comes back in r0 at **0xca63a** (after `bl GetRand`, the point already mapped V); the game then does `(r0 & 0x7fffffff) % n` via `__aeabi_idivmod`. So force by writing r0 at 0xca63a so that `(r0 & 0x7fffffff) % r4` is the wanted value, e.g. r0 = wanted (when wanted < n). No return-address stack scan is needed. | V (structure) / I (hook) | 1.2.0 GameClass::Rand (0x3ec754) `GetRand(); (v & 0x7fffffff) % n` = same. 1.1.3 GameClass::Rand 0xca628 above. |
| 11 | the rect bytes (498,54,140,220 as 4 floats 0x43f90000 0x42580000 0x430c0000 0x435c0000) exist in 1.1.3 as **two code-local literals**: file 0x8bf5c (inside `BattleClass::SetBtlPlayerCommand` 0x8bd48) and 0x8eb14 (inside `BattleClass::InitTargetCursor` 0x8e6a4). 1.2.0 has one copy at vaddr 0x16fbb0 (file 0x6fbb0), so the TSV note "bytes are zero" was reading the file at the vaddr; the data is there. | V | scan of both .so for the four floats. |
| 12 | `GameClass+0x74f18` | V | GetHelpTotalLineCount 1.2.0 0x3f3470 `*(this+0x7bfd8)+param*4 - 1`; 1.1.3 0xcecb8 `*(this + 0x74f18) + param*4 - 1`; GetHelpPageCount also 0x74f18, GetHelpColumnCount 0x74f14 (1.2.0 0x7bfd4 neighbour). |

## struct_off rows 13-68, per use site

Row 13 `0xc`:
- FieldClass+0xc (view width, SceneDraw writes 640): 0xc, V (FieldClass::SceneDraw 1.2.0 0x3b0328 writes 8 bytes at +0xc/+0x10 (w,h); 1.1.3 0xb12d4 area `*(this+0xc) = (...)*640`, `*(this+0x10)`).
- MenuItem +0xc (enabled byte): +8, V. - MenuClass +0xc (previous mode): 0xc, V (InitMenuMode `== 0xd` both).
- widget table entry +12 (w), formation entry +12 (flags), character record ints: unchanged (int-only structs; chara `param_1[3]` indexes identical in MoveCharaControl), V/I.
Row 14 `0xd`: MenuItem +0xd (visible byte) -> **+9**, V (MenuItem::Initialize 0x101 pair at +0xc/+0xd vs +8/+9).
Row 15 `0x10`: MenuClass mode: 0x10, V (MenuFunc `*(this+0x14) != *(this+0x10)` both). MenuWidget node item `node+0x10` -> **node+8**, V (Update). MenuItem +0x10 byte -> +0xc, V. Chara record +0x10 unchanged, I.
Row 16 `0x12`: MenuItem (JobsMenuButton child) toggle byte +0x12 -> **+0xe**, V (CheckEscape `lVar13+0x12` vs `iVar1+0xe`; BattleSceneInit `child[1]+0xe = this[0x6409]`).
Row 17 `0x14`: BTLACT enemy flag -> +0x10 V (priority table). MenuItem +0x14 byte -> +0x10 V. MenuClass +0x14 next mode: 0x14 V.
Row 18 `0x18`: widget table stride 0x18 unchanged V (AddWidget both); JobsMenuListControl row record stride 0x18 -> **0x14** V (Create: `*0x14`, 5 words); MenuItem mode +0x18 -> +0x14 V; chara `[6]` unchanged I.
Row 19 `0x20`: MenuWidget list head +0x20 -> **+0x10** V; MenuClass +0x20 selection unchanged V; BattleClass `who` +0x6e20 -> **+0x63f8** V (SetBtlPlayerCommand `this[0x6e0d]`/`+0x6e20` vs `this[0x63e9]`/`+0x63f8`); the `[sp+0x20]` in ctrlui_hooks is a stack slot (no struct).
Row 20 `0x24`: App (the object `*GameClass`) held/trigger words: 1.2.0 App+0x24 held, +0x28 trigger, +0x2c held-in, +0x30 trigger-in -> 1.1.3 **App+0x18 held, +0x1c trigger, +0x20 held-in, +0x24 trigger-in** (GameClass::SetKeyData 1.1.3 is a real function: `uVar2 = *(app+0x20) | *(app+0x18)`, `uVar5 = *(app+0x24) | *(app+0x1c)`, then clears +0x1c, +0x20, +0x24; 1.2.0 inlines the same merge in GameClass::run) V. The GameClass-side copies: held 0x17544 -> 0x16644, trigger 0x17548 -> **0x16648**, repeat 0x1754c -> **0x1664c**, repeat key 0x17550 -> 0x16650, counter 0x17554 -> 0x16654 (KeyTrigger/KeyRepeat both). MenuClass +0x24 (member pos) unchanged V.
Row 21,22 `0x38/0x3c`: MtxTexture width/height unchanged V (DrawBtlBg both: `*(tex+0x38)`, `*(tex+0x3c)`, loaded flag `*(tex+4)`). NOTE: 1.1.3 DrawBtlBg uses **GetTexture(9)**, 1.2.0 GetTexture(0xc). MenuClass +0x38 member unchanged V.
Row 23 `0x40`: MenuClass state unchanged V; MenuWidget result +0x40 -> **+0x24** V.
Row 24 `0x44`: MenuClass +0x44 unchanged V (MenuFunc `if (-1 < +0x44) +0x40 = +0x44` both); MenuWidget result +0x44 -> **+0x28** V.
Row 25 `0x48`: MtxPrimitive capacity +0x48 -> **+0x30** V (MtxPrimitive::Init stores param_3 there; 1.1.3 object is 0x44 bytes, `_MALLOC(0x220)` for 8 = FieldSceneInit); MenuWidget result row +0x48 -> +0x2c V; MenuItem +0x48 orig w -> +0x3c V.
Rows 26/27 `0x50/0x54`: MenuItem/list scroll sx, sy -> **+0x44 / +0x48** I (Initialize zero-pairs line up; CalcTouchIndex consistent).
Row 28 `0x68`: JobsMenuSlidePad finger position -> **+0x5c**, V (TouchDown `operator-(+0x68, +0xac)` vs `operator-(this+0x5c, this+0x9c)`); pad centre +0xac -> +0x9c; pressed +0xf -> +0xb; +0xa2/+0xa3/+0xa4 -> +0x92/+0x93/+0x94 (Initialize).
Row 29 `0x78`: MenuItem text pointer -> **+0x6c** V (SetText).
Row 30 `0x80`: literal 0x80 in DrawBtlBg: same constant V; MenuItem +0x80 (font 0x12) -> +0x70 V.
Row 31 `0xc8`: list row array -> **+0xb4** V (JobsMenuListControl::Create; FieldClass select list = FieldClass+0xfc08 -> +0xd890).
Rows 32-35 `0xd0 0xd4 0xd8 0xdc`: list cell w, h, half w, half h -> **+0xb8, +0xbc, +0xc0, +0xc4**; 0xd0/0xd4 V (CalcTouchIndex), 0xd8/0xdc I (Draw uses +0xc0/+0xc4 as the half-cell offsets).
Rows 36-38 `0xe4 0xe8 0xec`: BattleClass shake flag/x/y -> **+0xc0 / +0xc4 / +0xc8** V (DrawBtlBg `(this+0xe4)&1`, `+0xec`,`+0xe8`  vs `this[0xc0]&1`, `+200`, `+0xc4`; note 1.2.0 reads y from +0xec and x from +0xe8).
Row 39 `0xf8`: list selection -> **+0xe0** V (Initialize order; `+0xb1` -> +0xa1).
Row 40 `0x2bc`: MenuClass item-page mode unchanged **0x2bc** V (ItemFunc 0xd7b20 case body at 0xd7c4e: `movs r0,#0xaf; lsls r0,#2; ldr r0,[r5,r0]; orr 2; cmp #2` = 1.2.0 `(+700 | 2) != 2`).
Row 41 `0x3a8`: FieldClass divergence param table -> **+0x360** (+8*i, +4 = target line) V (SetDivergeParam both); also +0x390 -> +0x348, +0x39c (count) -> +0x354.
Row 42 `0x890`: MenuClass help selection -> **+0x7fc** V (HelpFuncPage: GetHelpPageCount(*(this+0x890)) vs `*(this+0x7fc)`; +0x88c -> +0x7f8, +0x894 -> +0x800).
Row 43 `0x8a4` -> **+0x810**, V (AddWidget). Row 44 `0x8a8` -> **+0x814** V.
Row 45 `0xba8` -> **+0xb14** V (HelpFuncPage `== 0x186` compare both). Row 65 `GC+0x35008` = MenuClass+0xba8 -> **GC+0x32b60** (0x3204c+0xb14) V.
Rows 46-49 world map (ExecWorldMap 0xdb544): pan x `0xc58` -> **+0xba4**, pan y `0xc5c` -> **+0xba8**, zoom x `0xc60` -> +0xbac, zoom y `0xc64` -> **+0xbb0**, target x `0xc68` -> +0xbb4, target y `0xc6c` -> **+0xbb8**. V (the 3.5 clamp pair, the `target = pan` copy at the end of both, and the `384 - zoom*384` clamp). B45's 0xbc0 vote for 0xc64 was wrong.
Row 50 `0x6cf0` -> **0x6308** V (priority table).
Row 51 `0x6e34` -> **0x6408** I (`this[0x6e34]=1` in BattleSceneInit vs `this[0x6408]=1`; its neighbour `this[0x6e35]` -> 0x6409 is V: auto flag `child[1]+0xe = this[0x6409]`).
Row 52 `0x6e38` -> **0x640c** V (BattleSceneInit: new MenuWidget stored there). Row 53 `0x6e40` -> **0x6410** V (the drawer JobsMenuItemListControl, SetSize(0x24a,0x113,0xa0,0x6d) both); its child array `+0xb0` -> **+0xa0** V; drawer button `0x6e48` -> 0x6414.
Rows 54/55 `0x6e58 / 0x6e60` -> **0x641c / 0x6420** V (SetBtlPlayerCommand stores the two arrows in that order); command list `0x6e50` -> 0x6418, widget `0x6e70` -> 0x6428, `0x6e80` -> 0x6434.
Rows 56/57 `0x7e84 / 0x7e88` -> **0x742c / 0x7430** V (CheckEscape: `++ +0x7e84; if < +0x7e88 return`); `0x7e80` -> 0x7428.
Rows 58/59 ready-queue ring: head `0x7fe8` -> **0x74e8**, tail `0x7fec` -> **0x74ec** (row 58), entries `0x7ff0` -> **0x74f0**, entry size 8 -> **4** (row 59) V (GetMenuQueue / AddMenuQueue, 13 slots both).
Row 60 `0xdbb0` -> **FieldClass+0xbea4** V (FieldSceneInit: MtxPrimitive array, `MtxPrimitive::Init(p,4,1,0xccc)` both); entry stride 0x60 -> **0x44**.
Row 61 `0xf3f0`: event tables 0xf3d8 count / 0xf3e0 headers / 0xf3e8 line counts / 0xf3f0 line pointers -> **0xd2bc / 0xd2c0 / 0xd2c4 / 0xd2c8** I (B45 0xf3d8 -> 0xd2bc plus 4-byte pointers; LoadMap function not read).
Rows 62/63 `0xfbe8 / 0xfbf0` -> **0xd880 / 0xd884** V (FieldSceneInit: JobsMenuButton(3,2,..,0x21c,..) and (3,3,..) stored there; also widget 0xfbd8 -> 0xd878, slide pad 0xfbe0 -> 0xd87c, select widget 0xfc00 -> 0xd88c, 0xfbf8 -> 0xd888, 0xfc10 -> 0xd894).
Row 64 `0x1a130` -> **0x191b8** V (OFFSETS.md, play time ms, runtime verified).
Row 66 `0x4de60` -> **0x488dc** V (priority table).
Row 67 `0x4e0f8` -> **0x48a88** I (B45: 0x4e0c8 -> 0x48a58; the field is 0x30 above it and no pointer sits between; B45's lone vote 0x48a88 agrees). `0x4e0ec` -> 0x48a7c I.
Row 68 `0x7bfd8` -> **0x74f18** V.

## Runtime checks for Worker M

1. Row 6-8 (DrawShopBg loop): open a shop; observe r6 at 0xe03ce / 0xe0444 / 0xe0448 each frame: expect r6 = 0xc8 then 0xc9, r5 = tab x + 0x75 then + 0x15c, `[sp,#0x40]` = 1 for the inactive tab.
2. Row 17 / BTLACT array: in a battle read `BC+0x180 + i*0x780`: byte 0 = 1 for each live actor, `+0x10` = 1 for enemies (0 for players), enemies' `+0x5ec/+0x5f0` = base x/y; check the enemy count loop limit (16?) by dumping 16 slots.
3. Row 60 (tile batches): `FieldClass+0xbea4` holds a heap pointer; 8 batches of stride 0x44, capacity word `+0x30` = 0xccc at the first field frame.
4. Row 61 (event tables): in a field with events, `FieldClass+0xd2bc` = event count (small int); `+0xd2c0`, `+0xd2c4`, `+0xd2c8` = three heap pointers.
5. Row 67: with a Yes/No dialog on screen, `GC+0x48a88` flips 0/1 with the cursor; `GC+0x48a7c` = 10 while the dialog waits (1.2.0 compares `+0x4e0ec == 10`).
6. Row 51: `BC+0x6408` is 1 during a battle.
7. Rows 26/27, 32-35 (list scroll and cell metrics): open the item list; `list+0xb8` = cell width (e.g. 216-ish), `+0xbc` = row pitch, `+0x44/+0x48` scroll; `+0xc0/+0xc4` = half of them.
8. Row 10: with a forced r0 at 0xca63a, check the resulting Rand(n).

## Ready-to-apply TSV changes (row symbol, new v113, new confidence)

For multi-site rows the v113 cell holds the main/first site and the note should say "per site, see V113-OPEN-ROWS-B47.md".

```
GameClass::TitleScene()+0x440	ABSENT	V
GameClass::TitleScene()+0x450	ABSENT	V
GameClass::TitleSceneDraw(MtxGraphics3D*)+0x588	ABSENT	V
MenuClass::DrawShopBg(MtxGraphics3D*)+0x388	0xe03ce (2nd loop iteration, r6==0xc9)	V
MenuClass::DrawShopBg(MtxGraphics3D*)+0x3f4	0xe0444 (2nd loop iteration)	V
MenuClass::DrawShopBg(MtxGraphics3D*)+0x3f8	0xe0448 (2nd loop iteration, flag [sp,#0x40])	V
MenuWidget::Update()+0x104	ABSENT	V
GameClass::Rand wrapper f_380768 (calls rand())	GetRand 0x7c93c; hook GameClass::Rand 0xca63a (r0), n in r4	V
rodata (498,54,140,220) battle list rect	0x8bf5c (SetBtlPlayerCommand) and 0x8eb14 (InitTargetCursor)	V
GameClass+0x7bfd8 help line table ptr	0x74f18	V
off 0xc	per site: FieldClass 0xc; MenuItem 0x8; MenuClass 0xc	V
off 0xd	0x9 (MenuItem)	V
off 0x10	per site: MenuClass 0x10; MenuWidget node item 0x8; MenuItem 0xc	V
off 0x12	0xe (MenuItem child toggle)	V
off 0x14	per site: BTLACT 0x10; MenuItem 0x10; MenuClass 0x14	V
off 0x18	per site: table 0x18; list rows 0x14; MenuItem 0x14	V
off 0x20	per site: MenuWidget list 0x10; MenuClass 0x20; BattleClass who 0x63f8	V
off 0x24	per site: App 0x18; MenuClass 0x24	V
off 0x38	0x38 (MtxTexture; MenuClass)	V
off 0x3c	0x3c (MtxTexture)	V
off 0x40	per site: MenuClass 0x40; MenuWidget result 0x24	V
off 0x44	per site: MenuClass 0x44; MenuWidget result 0x28	V
off 0x48	per site: MtxPrimitive 0x30; MenuWidget 0x2c; MenuItem 0x3c	V
off 0x50	0x44 (MenuItem/list scroll x)	I
off 0x54	0x48 (MenuItem/list scroll y)	I
off 0x68	0x5c (SlidePad finger)	V
off 0x78	0x6c (MenuItem text ptr)	V
off 0x80	per site: literal 0x80; MenuItem 0x70	V
off 0xc8	0xb4 (list row array)	V
off 0xd0	0xb8	V
off 0xd4	0xbc	V
off 0xd8	0xc0	I
off 0xdc	0xc4	I
off 0xe4	0xc0	V
off 0xe8	0xc4	V
off 0xec	0xc8	V
off 0xf8	0xe0	V
off 0x2bc	0x2bc	V
off 0x3a8	0x360	V
off 0x890	0x7fc	V
off 0x8a4	0x810	V
off 0x8a8	0x814	V
off 0xba8	0xb14	V
off 0xc58	0xba4	V
off 0xc5c	0xba8	V
off 0xc64	0xbb0	V
off 0xc6c	0xbb8	V
off 0x6cf0	0x6308	V
off 0x6e34	0x6408	I
off 0x6e38	0x640c	V
off 0x6e40	0x6410	V
off 0x6e58	0x641c	V
off 0x6e60	0x6420	V
off 0x7e84	0x742c	V
off 0x7e88	0x7430	V
off 0x7fec	0x74ec	V
off 0x7ff0	0x74f0 (entry size 4)	V
off 0xdbb0	0xbea4 (entry stride 0x44)	V
off 0xf3f0	0xd2c8	I
off 0xfbe8	0xd880	V
off 0xfbf0	0xd884	V
off 0x1a130	0x191b8	V
off 0x35008	0x32b60	V
off 0x4de60	0x488dc	V
off 0x4e0f8	0x48a88	I
off 0x7bfd8	0x74f18	V
```

Still open: rows 4, 5 (MenuClass::InitMenuItemCtrl +0x85c / +0xae8; 1.1.3 function 0xd2a64).
