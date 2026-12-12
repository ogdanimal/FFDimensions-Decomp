# 1.1.3 look sites, group Lb1 (worker B50, 12-09) -- PARTIAL (one open check, see end)

Static only (Capstone Thumb + Ghidra C). 1.1.3 addresses = vaddr, Thumb bit cleared (entry rows: function start). Call args: r0=this, r1=gfx, r2.. as the 1.2.0 w0.. up to r3, then [sp+0], [sp+4], ... for arg 4, 5, ... (outgoing stack area, valid at a hook placed before the `bl`).
DrawBorderWindow(this,gfx,x,y,w,h,alpha,style,a8,bool): r2=x, r3=y, [sp]=w, [sp+4]=h, [sp+8]=alpha, [sp+0xc]=style, [sp+0x14]=bool. Soft-float DrawIcon/DrawImageEx: float args go r2, r3, [sp], [sp+4]...
1.1.3 `MenuClass::DrawEdge(this,id)` (thunk 0x106fec) draws a border window from layout record `id` (GetLayoutDataParam 2,3,6,7): it has NO x argument, so "w2 = -2000" becomes "skip the call" (hook before the bl, advance past it). It ignores `this`.
Conf: V = same role and data flow; I = inferred. No ABSENT in Lb1.

Orchestrator check (12-09): Capstone of 1.1.3 0xd0244..0xd05cc: 0xd024e loads the style from [sp,#0x6c] (computed) and 0xd05b8 stores the constant r5, which supports the 0x3f4c08 / 0x3f4d6c swap (both share one hook case in ctrlui_hooks.c). TSV change list applied (23 rows). The PARTIAL mark only means the 60% stop: every Lb1 site has an answer.

## Table
| 1.2.0 | case | 1.1.3 | insn | register / stack map | conf | evidence |
|---|---|---|---|---|---|---|
| 0x4138e4 | MenuWidget::Draw entry | 0xe93ae (fn, TSV 0xe93af) | push {r4-r7,lr} | item x0->r0; lr->r14 | V | prologue `push r1->r4`, list head [r0+0x10] (B47 map) |
| 0x3ac178 | JobsMenuButton::Draw entry | 0x9db18 | push {r4-r7,lr} | item->r0; type +0xa4 -> +0x94; hand byte +0xb4 -> **+0xa4** | V | same switch (cases 1-7, 9-12, default 0); `if (this[0xb4]) DrawCursor` = `param_1[0xa4]` |
| 0x3ae7fc | MemberInfoItem::Draw entry | 0x9fca8 | push {r4-r7,lr} | item->r0; +0xb8/+0xb9 -> **+0xa0/+0xa1** (NOT 0xa8/0xa9); +0xa8 -> +0x98; y,h +0x2c,+0x34 -> +0x20,+0x28 | V | B48 ctor/Draw flags; MenuClass fields below 0x300 unchanged |
| 0x40f06c | DrawLR entry | 0xe5af8 | push {r4-r7,lr} | r0 = MenuClass (return 1 = skip) | V | name+prologue |
| 0x40fcc0 | DrawPlayerIconList entry | 0xe6728 | push {r4-r7,lr} | r0 = MenuClass | V | same |
| 0x419458 | SlidePad::Draw entry | 0xee078 | push {r4-r7,lr} | item->r0; FieldClass+0xfbe0 -> +0xd87c | V | FieldSceneInit stores |
| 0x40c51c | DrawItem list row frame | 0xe372c | bl 0x1019dc (DrawBorderWindow) | w2->r2 (x) | V | call order DrawCursor, DrawBorderWindow, DrawMenuItem in both |
| 0x40bb5c | DrawAbility row frame | 0xe3018 | bl DrawBorderWindow | w2->r2 | V | the one DrawBorderWindow in the row loop (asm order differs, C order same) |
| 0x40d208 | DrawMagic list 1 | 0xe425e | bl DrawBorderWindow | w2->r2 | V | DrawWindow/SetScissor/BW/DrawIcon/DrawCursor/ResetScissor sequence |
| 0x40d7f0 | DrawMagic list 2 | 0xe4642 | bl DrawBorderWindow | w2->r2 | V | same sequence after FillRect e454e |
| 0x40dda0 | DrawEquip slot rows | 0xe4ade | bl DrawBorderWindow | w2->r2 | V | first BW after 2 GetLayoutDataParam |
| 0x40e6ac | DrawEquip list rows | 0xe529a | bl DrawBorderWindow | w2->r2 | V | last BW, then FillRect e52dc, ResetScissor |
| 0x405c4c | DrawHelpColumn row | 0xde54c | bl DrawBorderWindow | w2->r2 | V | only BW |
| 0x405cb0 | DrawHelpColumn hand | 0xde5a2 | bl 0x106d8c (DrawLayoutData) | w2->r2 (id r1=0x17c, r3=y) | V | id 0x17c verified in r1; guarded by row == +0x7fc |
| 0x408164 | DrawShopBg tab 1 | 0xe03ce | bl DrawBorderWindow | w2->r2 (also [sp+0x30]) | V | loop of 2 in 1.1.3: ONE site for both tabs |
| 0x408238 | DrawShopBg tab 2 | 0xe03ce | same call, 2nd iteration | same | V | collapsed, hook sets r2 both times |
| 0x408874 | DrawShopItemBuy | 0xe094c | bl DrawBorderWindow | w2->r2 | V | only BW |
| 0x409354 | DrawShopItemSeal | 0xe12d2 | bl DrawBorderWindow | w2->r2 | V | only BW |
| 0x3ae07c | EquipList slot bar | 0x9f63a | bl DrawBorderWindow | w2->r2 | V | 2nd of 2 BW (label cell 9f5fa stays) |
| 0x4103e0 | AbilityWindow bar 1 | 0xe6d62 | bl DrawBorderWindow | w2->r2 | V | DrawWindow, DrawString, BW pairs x2 |
| 0x4105a8 | AbilityWindow bar 2 | 0xe6f0e | bl DrawBorderWindow | w2->r2 | V | same |
| 0x40c268 | DrawItem pill 0x93 frame | 0xe3584 | bl 0x106fec DrawEdge (r1=0x93) | w2 none: **skip call** | V | layout id 0x93 same as 1.2.0 rect source |
| 0x40c2f8 | DrawItem pill 0x95 frame | 0xe358c | bl DrawEdge (r1=0x95) | skip call | V | same |
| 0x40c1b4 | Use label | 0xe3568 | bl DrawLayoutData(r1=0x93) | w2->r2 | V | r2=r3=r4 (0) |
| 0x40c1cc | Discard label | 0xe357e | bl DrawLayoutData(r1=0x95) | w2->r2 | V | same |
| 0x40c390 | DrawItem mode hand | 0xe3600 | bl 0x102e1c (DrawCursor) | w2 (y, -2000)->r2 | V | r1=x,r2=y; note the 1.2.0 comment says w1=y,w2=x, code is x=w1,y=w2 (hook hides via y) |
| 0x3f4c08 | ListControl empty-cell frame | **0xd05c8** | bl DrawBorderWindow | list x20 -> [sp+0x54]; w2->r2 | V | style [sp+0xc]=0 constant (1.2.0 `mov w7,wzr`) |
| 0x3f4d6c | ListControl item-cell frame | **0xd0260** | bl DrawBorderWindow | list x20->[sp+0x54]; row w22->[sp+0xac]; col x28->[sp+0xd0]; gfx x1->r1; x w2->r2; y->r3; w->[sp]; h->[sp+4]; w2..w5 for list_sel_bar as these | V | style computed ([sp+0xc]=[sp+0x6c]) like 1.2.0 csel w7; TSV had the two swapped |
| 0x3ac854 | JobsMenuButton cursor | 0x9e2de | bl DrawCursor | w1->r1 (=0) | V | only DrawCursor |
| 0x3ae9f0 | MemberInfo 2nd cursor | 0x9fe6a | bl DrawCursor (1.2.0 tail b) | w1->r1 (=0) | V | 2nd DrawCursor |
| 0x417278 | PurchaseItemCell cursor | 0xec302 | bl DrawCursor (1.2.0 tail b) | w1->r1 (=2) | V | only DrawCursor, r1=2 both |
| 0x40a0bc | MainMenu entry frame | 0xe1d20 | bl DrawEdge(r1=r4 id) | loop ids 0x33..0x3c; skip call | V | DrawLayoutData(r4,0,0)+DrawEdge loop |
| 0x40a428 | MainMenu mode-7 frame | 0xe1e92 | bl DrawEdge(r1=r4) | skip call | V | 2nd loop |
| 0x40a6c8 | MainMenu hand | 0xe2006 | bl DrawCursor | w1->r1 (= [sp+0x14]-8) | V | x=r1 set at e1ffe |
| 0x3ae8b4 | MemberInfo row frame | 0x9fd46 | bl DrawBorderWindow | w2->r2 (=0); w7 style->[sp+0xc]; item widget compare via g_draw_widget | V | alpha [sp+8]=0xff, w/h = item +0x24/+0x28 |
| 0x409f54 | MainMenu id 0x2e | 0xe1c90 | bl DrawLayoutData (shared tail) | w1->r1 (id), w2->r2 | V | mode-7 path `movs r1,#0x2e; b e1c88` |
| 0x40ecb4 | DrawStatus cell 1 | 0xe583c | bl DrawBorderWindow | w2->r2 | V | BW, 2x DrawLayoutData, BW, 2x DrawString both |
| 0x40ef58 | DrawStatus cell 2 | 0xe599c | bl DrawBorderWindow | w2->r2 | V | same |
| 0x40d36c | DrawMagic grid hand | 0xe4382 | bl DrawCursor | w1->r1; MENU+0x40 same | V | guarded by selected id literal |
| 0x40b640 | DrawJob 0x45 frame | 0xe2d04 | bl DrawEdge(r1=0x45) | skip call | V | consecutive DrawEdge 0x45, 0x46 |
| 0x40b6d0 | DrawJob 0x46 frame | 0xe2d0a | bl DrawEdge(r1=0x46) | skip call | V | same |
| 0x40619c | DrawWidget DrawButton | 0xde8a6 | bl 0x102dbc | x26 entry -> **r5** (id=[r5]); w2->r2 | V | entry {id,x,y,w,h,flags}, stride 0x18, +0x810; loop var r5 |
| 0x406100 | pressed FillRect | 0xde974 | bl 0x104a6c | x26->r5; w1->r1 (x) | V | r1=[r5+4] |
| 0x406134 | highlight FillRect | 0xde99c | bl 0x104a6c | x26->r5; w1->r1 | V | same |
| 0x405f7c | DrawWidget DrawIcon | 0xdea4a | bl 0x1015ac | x26->r5; s0 (x float)->**r3** (float bits) | V | r2=icon id, r3=[sp+0x3c] |
| 0x406000 | DrawWidget DrawString | 0xdeaba | bl 0x10159c | x26->r5; w2 str->r2; w3 x->r3 | V | order in code differs (DrawButton first) but same per-entry role |
| 0x3f4f8c | list hand | 0xd062a | cmp r0,#0 | this x20->r6 (=[sp+0x54]); w8->r0 (flag); x24 row->[sp+0x68]; [sp+0x40] col->[sp+0x64] | V | B49, re-read |
| 0x3f4980 | ListControl::Draw entry | 0xcff30 | push {r4-r7,lr} | x0->r0 (this), x1->r1 (gfx) | V | prologue |
| 0x3ecd50 | save AddWidget k=0 | 0xcaaa8 | bl 0x10628c | r0 menu, r1 id=0x4e20, r2 x, r3 y, [sp]=0x250 w, [sp+4]=h (w5), [sp+8]=8; latch g_sv_on on r1==0x4e20 | V | one loop call (B48) |
| 0x3ecdb8 | k=1 | 0xcaaa8 | same call | y r3 -= k*(0x58-SAVE_P) (=SAVE_P*k at 44), h [sp+4] | I | no own site |
| 0x3ece20 | k=2 | 0xcaaa8 | same | same | I | no own site |
| 0x3ece88 | k=3 + capture | 0xcaaa8 | same | capture r0,r2, adjusted r3 when r1==0x4e23 | V | last iteration |
| 0x3ece8c | rows 5,6 | 0xcaabe | ldr r0,[sp,#0x10] | menu = r4; AddWidget args as above | V | first insn after loop (r6==0) |
| 0x3ecec0 | SetScroll | 0xcae0 | bl 0x10629c | w2->r2 (=0x58) | V | movs r2,#0x58 at cadda |
| 0x3eebb0 | DrawSaveSlot pitch | 0xcbf20 | push {r5} | w10->r5 | V | r5=0x58 -> muls |
| 0x3eec5c | DrawEdge h | 0xcbf20 | same insn | w4 -> same r5 ([sp+0x48] -> [sp]) | V | one hook covers both |
| 0x402c58 | SelectMember Back | 0xdc2ea (TSV 0xdc2e8 ok) | str r5,[r4,#0x14] | m x19->r4 | V | single zero store after ReserveSE |
| 0x3fd7e4 | AbilityFunc case 0x17 | 0xd71d6 | str r0,[r4,#0x14] (r0=0) | m->r4 | V | case 0x17 `this+0x14=0` both |
| 0x3fdd6c | Ability B after SetJobStatus | **0xd73f2** | str r5,[r4,#0x14] (r5=0) | m->r4 | V | after ReserveSE+SetJobStatus d73ee; TSV 0xd793c stores 5 |
| 0x400458 | EquipFunc Back | 0xd9aea | str r0,[r6,#0x14] | m->r6 | V | zero store after ReserveSE |
| 0x3ea424 | ScrollBar track | 0xc8f04 | bl 0xffc6c (DrawImageEx) | w22 (bar y)->[sp+0xb8]; w21 -> param_8 [sp+0xbc] minus caps (total h = [sp+0xbc]); x27 top cap -> [sp+0x68]; x28 bottom cap -> [sp+0x54]; s1 y -> r3; s3 h -> [sp+4] | V | 6 DrawImageEx in same order |
| 0x3ea494 | top cap | 0xc8f7e | bl DrawImageEx | s1 -> r3 (= -1000.0 = 0xc47a0000) | V | r3=float(param_7) |
| 0x3ea50c | bottom cap | 0xc9002 | bl DrawImageEx | s1 -> r3 | V | same |

## CUI_UNK ids (1.1.3 values)
- CUI_BATTLE_6E38 = 0x640c (V; BattleSceneInit alloc 0x34 MenuWidget, literal 0x7e498)
- CUI_FIELD_FBE0 = 0xd87c, FBE8 = 0xd880, FBF0 = 0xd884 (V; FieldSceneInit literals 0xa0aec/b04/af8; FC00 0xd88c consistent)
- CUI_ITEM_B4 = 0xa4 (V, JobsMenuButton hand byte)
- CUI_ITEM_B9 = 0xa1 and the B8 use in 0x3ae7fc = **0xa0**: id CUI_ITEM_B8 (=0xa8, list header flag, padui) is shared with this case; split it (new id for MemberInfoItem +0xb8 -> 0xa0)
- CUI_MENU_38 = 0x38, CUI_MENU_44 = 0x44, CUI_MENU_2B4 = 0x2b4 (V, unchanged below 0x300; same users in MagicFunc/MenuFunc)
- CUI_CAP_8 = 0x8 (V; int16 at cap record +8, record stride 10)
- (not Lb1) ITEM_D8/DC, WHO_8 etc. untouched.

## Runtime checks for Worker M
1. 0xd05c8/0xd0260 swap: battle command list: only the focused cell gets the bar, empty cells frameless.
2. DrawEdge skip sites: confirm no side effect lost; r0 is junk there (DrawEdge ignores it).
3. 0xe03ce fires twice per frame (r6 0xc8/0xc9) and both tabs frameless.
4. list_sel_bar: 1.1.3 FillRect colour byte order (0x6482a6ff / 0x587aacff were RGBA for 1.2.0).
5. 0xd73f2 vs 0xd71d6: B in Ability list lands on the member pick (+0x44=1).
6. Scroll bar: at 0xc8f04 [sp+4] already holds h float when the hook runs; write float bits to r3 and [sp+4].
7. UNRESOLVED (why PARTIAL): JobsMenuButton type 0: 1.2.0 line `alpha = +0xb0; if (type != 0) alpha = 0xff`. I could not find the 1.1.3 equivalent (alpha var +0xa0) in the C; check at runtime that a type-0 button label is not dimmed (with +0xa0 = 0xa0/200). Not further analysed.
8. Save compact: first iteration latch g_sv_on at r1==0x4e20.

## Sites left
None unmapped. Open: item 7 only (hook semantics of 0x3ac178, not its address).

## TSV change list
symbol | new v113 | conf
- 0x3f4c08 | 0xd05c8 | V
- 0x3f4d6c | 0xd0260 | V
- 0x3fdd6c | 0xd73f2 | V
- 0x3fd7e4 | 0xd71d6 | V
- 0x402c58 | 0xdc2e8 (or 0xdc2ea) | V
- 0x40d208, 0x40d7f0, 0x405cb0, 0x408164, 0x40ecb4, 0x40ef58, 0x40c1cc, 0x40c390, 0x40a0bc, 0x40a428, 0x3ea424, 0x3ea494, 0x3ea50c | unchanged address | I->V
- 0x3ae9f0, 0x417278, 0x3ac854 | unchanged | V
- 0x3ecd50, 0x3ece88 | 0xcaaa8 | V ; 0x3ecdb8, 0x3ece20 stay I
