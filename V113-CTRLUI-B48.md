# 1.1.3 controller-UI blockers, answers (worker B48, 12-09)

Static only (Ghidra C of both libs, literal-pool constants re-read from the 1.1.3 .so with the vaddr = DAT - 0x10000 rule, Capstone Thumb for the call sites).
Answers refer to the items of docs/V113-CTRLUI.md section 5. V = same access seen in both versions, I = inferred. All 1.1.3 addresses are plain vaddrs
(Thumb bit cleared); add 1 for a function entry pointer. "App" = `*GameClass` (first word of GameClass), "GC" = GameClass.
Nothing here was run. Counts: V 14, I 1 (item 1 hook sites; the data under them is V), ABSENT 0, open 1 (item 17), item 14 was already resolved by M.


Orchestrator check (12-09): KeyTrigger 0xbf4b4 literal DAT_000cf4c8 re-read from the .so = 0x16648 (confirmed). Applied to
v113-hookmap.tsv: the 30 existing-row updates. Not applied (no TSV row yet): off 0x6e10, 0xe468, 0x4def8, 0x4e0e8, 0x1a140 and the
'New rows' block: Worker M adds those with their 1.2.0 addresses when it ports the hooks.

## PHASE (a): input and field walking

### Item 3: SetKeyData and the key words. V

| What | 1.2.0 | 1.1.3 |
|---|---|---|
| Function | `GameClass::SetKeyData` 0x3d8178 (a real function, called from `GameClass::run`) | **0xbb874** (Thumb entry 0xbb875), size 122. `this` = r0 = GameClass, `[r0]` = App. Called from `GameClass::run` (0xbb1c8) at **0xbb482** through the PLT stub 0x10575c, once per 30 Hz logic tick. |
| App words | +0x24 held, +0x28 trigger, +0x2c held-in, +0x30 trigger-in | **+0x18 held, +0x1c trigger, +0x20 held-in, +0x24 trigger-in** |
| Merge | held = +0x24 \| +0x2c, trigger = +0x28 \| +0x30 | held = +0x18 \| +0x20, trigger = +0x1c \| +0x24 (asm 0xbb880-0xbb894) |
| After merge | writes held back to App+0x24, zeroes +0x28, +0x2c, +0x30 | writes held back to App+0x18, zeroes +0x1c at once, +0x20 and +0x24 at the end (0xbb8e6 / 0xbb8e8) |
| GC held | +0x17544 | **GC+0x16644** (literal 0xbb8f0 = 0x16644) |
| GC trigger | +0x17548 | **GC+0x16648** (literal 0xbb8f4) |
| GC repeat | +0x1754c | **GC+0x1664c** (0xbb8f8) |
| last trigger key | +0x17550 | **GC+0x16650** (0xbb8fc) |
| repeat counter | +0x17554 | **GC+0x16654** (0xbb900) |
| Readers | `KeyTrigger` 0x3dd0b8 reads +0x17548, `KeyRepeat` reads +0x1754c, `KeyState` reads +0x17544 | `KeyTrigger` 0xbf4b4 reads **+0x16648**, `KeyState` 0xca6a4 reads **+0x16644**, `KeyRepeat` 0xca6bc reads **+0x1664c** (literals 0xcf4c8, 0xda6b8, 0xda6d0 re-read) |

Repeat logic is identical: a new trigger sets repeat = trigger, last = trigger, counter = 4; with no trigger and held == last key the counter counts down and re-arms the repeat = held (so holding a direction needs the held-in word to equal the last trigger key).

The key BIT VALUES are the same as 1.2.0 (padui KB_*): `BattleClass::GetCursorMove` 1.1.3 0x8d84c tests 0x10010 / 0x40040 / 0x20004 / 0x80100 (literals 0x9d930 / 93c / 948 / 954), the same four constants as 1.2.0 0x3959a4; Back = `KeyTrigger(0x400000)` (0x9b4b2, 0x9d200 ...), confirm = `KeyRepeat(0x100000)`, `KeyTrigger(0x82)` for the 1+7 pair.

Who writes the -in words in 1.1.3: `MoveMainProcess` (0xa3730) ORs the d-pad bits into App+0x20 (held-in) and App+0x24 (trigger-in), and 0x400000 / 0x200000 into App+0x24 for the soft keys. Same as 1.2.0 into +0x2c / +0x30. So padui's `write_bits(trig, held)` ports as: trigger bits -> `App+0x24`, held bits -> `App+0x20` (NOT +0x1c / +0x18: `MainScene::Run` zeroes those every frame, see item 4).

Hook shape: observe or decide at SetKeyData entry **0xbb875** (r0 = GC). Writing App+0x20 / +0x24 there is consumed by that very tick (one-tick pulse, cleared by SetKeyData itself).
Evidence: GameClass::SetKeyData 1.1.3 0xbb874 vs 1.2.0 0x3d8178 (same merge/repeat body, field offsets shifted).

### Item 4: getKeyEvent / tick entry. V

- 1.1.3 DOES call the Java static `getKeyEvent()I` (name string literal at 0xd1d9c, signature "()I" at 0xd1da0) from **`MainScene::Run` 0xd1c90** (size 514), once per Run call = once per rendered frame, before `App::run`. Same function and same place as 1.2.0 `MainScene::Run` (just before Paint 0x3f69bc; JNI "getKeyEvent", then `App::run`).
- Back key: the Java return bit 1 (value 2) becomes `App+0x1c = 0x400000` (asm 0xd1dd0-0xd1dda: `tst r4,#2 ... lsls #0x16 ... str r1,[r0,#0x1c]`). 1.2.0: `>>1 & 1` -> `+0x28 = 0x400000`. Run first zeroes App+0x18 and +0x1c (0xd1dcc / dce).
- Run also calls Java `assignBackButton(I)V` at its end (string at 0xd1e7c / 0xd1e80), same as 1.2.0.
- Consequence for the port: the host stub that answers `getKeyEvent` (jni32.c `java_call`) is itself the per-frame tick: call `padui_tick()` there, and return 2 to inject Back (equivalent of 0x400000 in the trigger word) without any guest hook. Pulses for A / d-pad go into App+0x20 / +0x24 (those are not touched by Run). No MainScene::Run hook is needed. If a guest hook is preferred: the call `bl CallStaticIntMethod` is at 0xd1da8; Run entry is 0xd1c91.
- Per logic tick (several per frame possible) use the SetKeyData entry of item 3.

### Item 14 / 15: CalcDir / CalcSubDir return contract. V

Same contract; keys.c can be ported as is.

- `JobsMenuSlidePad::CalcDir(float *mag)`: 1.1.3 **0xedc2c** (Thumb 0xedc2d), 1.2.0 0x419010. `this` r0, `float *` r1 (may be NULL: the slide-pad's own Update / Draw callers pass 0, 0xedf.. 156060 / 156083 / 156393 in the C). Return **r0**: 0 none, 1 up, 2 down, 4 left, 8 right. If r1 != 0, `*r1` = magnitude = `Length(finger - centre) / (min(animeRect w,h) / this[+0xa8])` (1.2.0 `/ param_1[0x2e]` = +0xb8).
- Angle sectors (degrees, ((int)ceil(atan2deg)+360)%360): down-ish 2 outside [0x2d, 0x13c); then <= 0x86 -> 8, <= 0xe0 -> 1, else 4. Identical to 1.2.0 (`uVar1 < 0x87` -> 8, `< 0xe1` -> 1, else 4, 2 for 0x13c..0x2c wrap).
- Early outs: `this[+0xb]` (pressed; 1.2.0 +0xf) and `this[+0x93]` (finger active; 1.2.0 +0xa3) must both be non-zero, else returns 0 and does not write `*r1`. When `*(GC+0x191c8) == 2` (1.2.0 GC+0x1a140; the "Control" setting) a finger farther than GetPadSize() returns 0.
- `CalcSubDir()`: 1.1.3 **0xee4cc** (Thumb 0xee4cd), 1.2.0 0x4199bc. `this` r0, returns r0: 10 down-right, 9 up-right, 5 up-left, 6 down-left, else 0. Angle windows from `CalcAngle` (0xee468): [20,70] -> 10, [110,160] -> 9, [200,250] -> 5, [290,340] -> 6 (float literals 0xfe564..0xfe580 re-read = 20/70/110/160/200/250/290/340), equal to 1.2.0's integer sectors 0x47 / 0xa1 / 0xfb / 0x155 minus 51. Same early-outs (+0xb, +0x93).
- Consumers (confirms the zones): `FieldClass::MoveMainProcess` 0xa3730 maps dir 1 -> 0x20000, 2 -> 0x80000, 4 -> 0x10000, 8 -> 0x40000 (same as keys.c dir_keybit) into App+0x20 / +0x24; its dead-zone is 0.005 (iPad, or `GC+0x191c8 == 1`) else 0.05 (literals 0xb3e00 / 0xb3e04). `FieldClass::MoveCharaControl` **0xa5ab8** uses thresholds 0.005 / 0.075 (setting 1 or iPad) else 0.05 / 0.15 (literals 0xb5e4c, e50, e54, e58 = 0x3ba3d70a, 0x3d4ccccd, 0x3d99999a, 0x3e19999a); same 0.05 / 0.075 / 0.15 zones as the keys.c comment (1.2.0 `+0x1a140 != 1`). A magnitude of 1.0 walks, 0.1 turns on the spot (setting != 1) in both.
- Pad object fields used by keys.c: finger +0x5c (1.2.0 +0x68), centre +0x9c (1.2.0 +0xac), pressed +0xb (1.2.0 +0xf), active +0x93 (1.2.0 +0xa3). keys.c `rt_pad_override` reads `pad+0xf` as "a finger is on the pad": use `pad+0xb`.
- Field-pad object pointer: `FieldClass+0xd87c` (1.2.0 +0xfbe0), as M already has.

## Items 1, 2, 5 - 13, 16, 17

### Item 2: sizes / ranges of the MenuWidget::Update callers. V

Method: scanned every Thumb `bl` to the Update stub (0x10137c) in the whole code range, mapped hits to functions. Ghidra's sizes are WRONG for functions whose body continues past a literal pool or jump-table cases (ItemFunc, SaveSceneExec, StartBattleMenuSkill), so use the "range" column (from start to the next real function start), not the size. LR is the return address (call site + 4, Thumb bit set): classify with `lr & ~1`.

| Function | start | range end (exclusive) | call site(s) with Update |
|---|---|---|---|
| BattleClass::BattleMain | 0x7ee80 | 0x7f3a4 | 0x7eeea |
| BattleClass::StartBattleMenuSkill | 0x8a470 | 0x8aa74 (Ghidra size 1384 ends 0x8a9d8: too short) | **0x8a9f2** (past Ghidra's end) |
| BattleClass::SelectTargetExec | 0x8b438 | 0x8bcb4 | 0x8b50a |
| BattleClass::BattleMenuMain | 0x8bf90 | 0x8c8d0 | 0x8c01e |
| BattleClass::BattleMenuSkill | 0x8c8d0 | 0x8ce2c | 0x8c9ae |
| BattleClass::BattleMenuItem | 0x8ce2c | 0x8d394 | 0x8cefe |
| BattleClass::BattleMenuEquipChange | 0x8d394 | 0x8d84c | 0x8d402 |
| FieldClass::MoveMainProcess | 0xa3730 | 0xa3e58 | 0xa3850 |
| FieldClass::MoveConnectCertify | 0xac504 | 0xac9cc | 0xac778 |
| FieldClass::MoveMessageSelect | 0xaee78 | 0xaeed8 | 0xaee8a |
| GameClass::DialogExec | 0xbcbf8 | 0xbccd8 | 0xbcc30 |
| GameClass::SaveSceneExec | 0xbcce4 | **0xbd880** (the body continues in fragment FUN_000cd586 at 0xbd586; Ghidra size 474 is only the head) | 0xbcd52 |
| GameClass::TitleScene | 0xbd880 | 0xbdfe4 | 0xbd9a0, 0xbda9e |
| MenuClass::MenuFunc | 0xd46cc | 0xd495c | 0xd47f4, 0xd488a |
| MenuClass::ItemFunc | 0xd7b20 | **0xd8bc8** (Ghidra size 56 = only the switch head; case bodies unlabelled; FUN_000e89cc at 0xd89cc is a fragment) | **0xd7d38** (in the unlabelled part) |
| MenuClass::MagicFunc | 0xd8bc8 | 0xd97bc | 0xd8d8a |
| MenuClass::ConfigFunc | 0xdaa50 | 0xdb0f0 | 0xdab80 |
| MenuClass::ExecWorldMap | 0xdb544 | 0xdbf6c | 0xdb5a6, 0xdb5ae |
| PurchaseScene::Exec | 0xea940 | 0xeb58e | 0xeb1f0, 0xeb23e (LIVE code here: calls Update; was dead code in 1.2.0) |
| PasswordScene::Exec | 0xec450 | 0xecb14 | 0xec8b2 |

Not callers in 1.1.3: `NameInputFunc` 0xdb32c (it uses MtxTextInputControl, no widget). Extra caller not in the 1.2.0 list: `MenuClass::UpdateMenuItemCtrl` 0xd3638 (28 bytes, call at 0xd364c, no static caller found: dead or called by pointer). Update itself: **0xe90ec** (Thumb 0xe90ed), size 546. A hook on it sees LR = call site + 4 | 1.
Evidence: bl scan vs functions.tsv; k_callers[] of padui.c lines 126-146 for the 1.2.0 side.

### Item 5: BattleClass back-attack word 1.2.0 +0x7de8 -> **+0x7390**. V
BattleDraw (1.2.0 0x385244 / 1.1.3 0x7faf4): `this[word] & 4` -> `Flip(gfx,1)` + `Translate(-490)`; DrawMenuActCursor (0x387704 / 0x817ac): `if (word & 4) x = 0x1ea - x`. 1.1.3 literals 0x8fda0 and 0x9184c both = 0x7390. Bit 4 = mirrored; bit 4 (`>>4&1`, boss no-escape) likewise follows the same word.

### Item 6: BattleClass +0x7c4c -> **+0x7200**. V
It is the "target mode" flag, not only the swipe pill: BattleDraw chooses `DrawPlayerParamWindowTargetMode` (flag set) vs `DrawPlayerParamWindow` + `DrawEnemyParamWindow` (flag clear). 1.2.0 `this[0x7c4c]` at 0x385244+0x...; 1.1.3 `this[0x7200]` (literal in the code, in the same if/else). Companion bytes in the same expression: `+0x6e0d` -> **+0x63e9**, `+0x6e18` -> **+0x63f4** (1.1.3 literals 0x8fdb8 / 0x8fdbc; 0x91844 = 0x63e9), `+0x6e20` (who) -> **+0x63f8** (0x91848), `+0x6e10` -> **+0x63ec** (0x91850). All V.

### Item 7: JobsMenuButton icon field and pill ids. V
- Icon id: 1.2.0 `+0xa8` -> 1.1.3 **+0x98**. ctor/SetParam: 1.2.0 0x3abd3c `this+0xa4 = param_1 (type), +8 = param_2 (id), +0xa8 = param_3 (icon)`; 1.1.3 SetParam 0x9d8e4 `+0x94 = type, +4 = id, +0x98 = icon` (initial -1 at +0x98, 0xa0 at +0xa0).
- Pill ids are the SAME: `BattleClass::InitTargetCursor` creates `JobsMenuButton(0, -4, 0xa3, ...)`, `(0,-5,0xa3,...)`, `(0,-2,0xa3,...)`, `(0,-3,0xa3,...)` with y 0xe9, w 0x40, h 0x28 in both versions in the same order (1.1.3 0x8e6a4, 1.2.0 0x396ee4), the "all" button `(0, id, 0xa1, ...)`, and the Back pill `(3, 2, 1, text, 500, 8, 0x88, 0x28)` (the 1.2.0 literal 0x88 = 136). So side-switch ids -5 / -3 and all-pills -2 / -4 carry over; the hidden-pill test `rd32(item + 0xa8) == 0xa3 && y == 233` becomes `item+0x98 == 0xa3` with y at item+0x20 (1.2.0 +0x2c), w +0x24, h +0x28.

### Item 8: BattleClass state +0x6de8 -> **+0x63c4**. V
BattleMain (1.2.0 0x384164 `*(this+0x6de8) = 0x500000005` when the pause button result == 2; 1.1.3 0x7ee80: `*(this+0x63c8) = 5; *(this+0x63c4) = 5` after `ReserveSE(10)`; the pair is +0x63c4/+0x63c8 = state / next state). 1.1.3 literals 0x8f1a4 = 0x63c4, 0x8f358 = 0x63c8. BattleDraw's `1 < state` test uses 0x63c4 too (0x8fda8). Pause = 5.
Also seen: drawer widget `+0x640c` (0x8f1b0), widget +0x6410 (0x8f34c), auto flag +0x6409 (0x8f350): matches OFFSETS.

### Item 9: dialog / purchase / save words. V (one I+)
| 1.2.0 | 1.1.3 | evidence |
|---|---|---|
| GC+0x4def0 dialog byte | **GC+0x48938** | `IsDialogExec` 1.2.0 returns this[0x4def0]; 1.1.3 IsDialogExec (literal 0xbcbf4 = 0x48938), also in MainFunc / MainDraw / StartDialog / EndDialog |
| GC+0x4def8 dialog state | **GC+0x48940** | DialogExec first test `== 2`: literal 0xcccb4 = 0x48940 |
| GC+0x4d958 purchase object, +0x4d968 active byte | **GC+0x48538, byte GC+0x48544** | MainFunc 1.1.3 asm 0xbb990-0xbb99c: `ldrb [GC+0x48544]`, `bl PurchaseScene::Exec` on `GC+0x48538`; 1.2.0 MainFunc `this[0x4d968]` then `PurchaseScene::Exec(this+0x4d958)` |
| GC+0x4e0c8 save active | **GC+0x48a58** | `IsSaveSceneExec` literal 0xccce0 |
| GC+0x4e0e8 prev / +0x4e0ec save mode | **GC+0x48a78 / GC+0x48a7c** | SaveSceneExec 1.1.3: `if (mode != prev) UpdateSaveSceneMode()` with literals 0xcd034 = 0x48a78, 0xcd038 = 0x48a7c; 1.2.0 `+0x4e0ec != +0x4e0e8` |
| GC+0x4e0f8 Yes/No cursor | **GC+0x48a88** (I+) | not read through a code line, but the literal 0x48a88 occurs in exactly SaveSceneExec (0xbd09c, 0xbd634) and InitSaveScene (0xca950), the same functions that use +0x4e0f8 in 1.2.0, and sits 0xc after the mode word like 1.2.0 |
| GC+0x4dee8 dialog widget | GC+0x48930 (I, -8 like the others) | not used by padui |

### Item 10: member / list fields. V
- `m + 0x38` in ctrlui_hooks.c:257 is **MenuClass+0x38** (the selected member), not an item field: unchanged, V (B47 row 21/22).
- JobsMenuMemberInfoItem hand flags: 1.2.0 ctor writes the 4 bytes +0xb8..+0xbb = (0,0,0,1); 1.1.3 `JobsMenuMemberInfoItem` ctor writes **+0xa0, +0xa1, +0xa2 = 0 and +0xa3 = 1**. So **+0xb8 -> +0xa0 (row hand), +0xb9 -> +0xa1 (blink hand), +0xba -> +0xa2, +0xbb -> +0xa3**. Draw confirms: 1.1.3 `JobsMenuMemberInfoItem::Draw` tests `[0xa3]` first, `[0xa2]`, then `[0xa1]` (line 60) and `[0xa0]` (line 69), same order as 1.2.0 `[0xbb] [0xba] [0xb9] [0xb8]`. Member pointer +0xa8 -> +0x98, anm +0xb0 -> +0x9c, mode +0xa4 -> +0x94 (ctor). NOTE hookmap rows `off 0xb8 / 0xb9 -> 0xa8 / 0xa9` are the ListControl header flag (per-site); the MemberInfoItem sites need 0xa0 / 0xa1.
- `JobsMenuItemListControl` selection 1.2.0 `+0xec` -> **+0xc8** (already V in the TSV): the InitMenuItemCtrl formation code writes `+0xec = 0` / 1.1.3 `+200 = 0` (0xc8) beside `SetActiveItem(0)`; first valid member ptr +0xe0 -> +0xc0, child count +0xac -> +0x9c, child array +0xb0 -> +0xa0.

### Item 11: addresses. V
`GameClass::DialogDraw` **0xbe81c** (Thumb 0xbe81d), size 372. `GameClass::GetSystemMessage` **0xc248c** (0xc248d), size 18 (`GetSystemMessage(this, id)` returns char*; 1.2.0 0x3dc084 / its sysmsg table). `GameClass::StartDialog` 0xcb498 (+ a 22-byte variant 0xce83c), `EndDialog` 0xce854, `SaveSceneDraw` 0xbe074, `DrawMoveCursor` 0xc7e88 (size 132). GameClass::MainDraw's DialogDraw call is already the hook 0xbc0b6.

### Item 12: FieldClass+0xe46c and the card game. V
- `FieldClass+0xe46c` -> **FieldClass+0xc354** (1.2.0 `+0xe468` -> **+0xc350**). `MoveCharaControl` (1.1.3 0xa5ab8; 1.2.0 line 104734 of the Ghidra C): `if (0 < this[+0xe46c] || (0 < this[+0xe468] && GetTouchInfo()+6 == 0)) { pad+0xa2 = 0; pad+0xa4 = 0 }`; 1.1.3 literals 0xb5e38 = 0xc354, 0xb5e3c = 0xc350. Same script-variable getter/setter case 5 / 7 (FieldClass var accessors) in both.
- The card game exists and runs in 1.1.3 (V113-WIDESCREEN.md row 306: `--map N:350`, `--var N:1:40:1000`, the SetTriggerKeyPush hooks 0xacf2e / 0xacf34 hit 448/448 frames and the hand lands on the tapped card), so those two hooks are runtime-confirmed (TSV still says I). `SetTriggerKeyPush` is 0xacd7c; `SetTriggerKeyTrigger` 0xad15c; `GetInputKeys` 0xacd30.

### Item 13: save-scene per-site addresses. V
`UpdateSaveSceneMode` 0xca998. The four unrolled 1.2.0 AddWidget sites are ONE loop in 1.1.3 (4 iterations, r6 = -4..-1 counter, r5 = y offset 2 + 0x58 k): a single call **0xcaaa8** (`bl` to the AddWidget stub) with r0 = menu, r1 = id (0x4e20 + k), r2 = x, r3 = y (= r5 + saved y), stack [sp] = w 0x250, [sp,#4] = h 0x58, [sp,#8] = type 8 (stm at 0xcaa9e). Compact list: at 0xcaaa8 set `[sp,#4] = SAVE_P` and `r3 -= (0x58 - SAVE_P) * k` with `k = r1 - 0x4e20`; capture x = r2 and the k == 3 adjusted y for rows 5 and 6. Rows 5, 6 (ids 0x4e24 / 0x4e25) are added at the first instruction after the loop, **0xcaabe** (r4 = menu, as it is also the SetScroll `this`). `SetScroll` call **0xcaae0** (V in TSV): r1 = 0x11c, r2 = **0x58 = row pitch** (movs at 0xcadda, arg index 2), same as 1.2.0 `x[2]`. `DrawSaveSlot` 0xcbf10: `movs r5,#0x58` at 0xcbf1e; r5 is the pitch for `muls` (0xcbf24) and is stored at 0xcbf4a to `[sp,#0x48]` = the `DrawEdge` height arg (0xcbf9e..0xcbfa0); one hook at **0xcbf20** with `r5 = SAVE_P` covers both 1.2.0 sites 0x3eebb0 and 0x3eec5c. Other pitch consumers in the same function: none seen.

### Item 16: name entry. V
The lever exists: `MenuClass::NameInputFunc` 0xdb32c, state 0: `if (GetTouchInfo()+0x10 == 0) return 0` (asm near 0xdb424, `ldrb [r0,#0x10]`), then `new MtxTextInputControl (0x1c)`, `StartInput(name buffer = this+0x5b0, 6)`, state 1. Setting that byte to 1 once per entry opens the box exactly as 1.2.0 0x401d8c does (same offset +0x10).
Host protocol (1.1.3 uses the native MtxTextInputControl, which calls Java): `StartInput` 0x7a614 -> Java **`createEditText(String initial, int maxLen)V`** (initial = the current name, maxLen = 6). `Update` 0x7a68c polls Java **`isEditTextExec()Z`**; while it returns true nothing happens; when it returns false the control marks done (`this[0x14] = 1`) and fetches **`getEditText()Ljava/lang/String;`**. `NameInputFunc` then accepts it only if `Length_MLS(text) < 7` (otherwise keeps the old name) and ends. So a modal host box = createEditText shows it prefilled, isEditTextExec returns 1 until the user confirms, then getEditText returns the text. Current stubs (createEditText = 0, isEditTextExec = 0, getEditText = "Sol") end input at once with "Sol".

### Item 17: the "2 hidden menu rows". OPEN (origin not found)
I could not find the phrase in CONTROLLER-UI.md, NOTES.md or padui.c (only M's own TODO in V113-CTRLUI.md line 134). Candidates, none provable:
1. Most likely: the config page-0 **"Control" row**, which the controller UI drops (CONTROLLER-UI.md line 25 and C2, line 331: "touch-only Control row dropped"). It is TWO hook sites in 1.2.0 (the label 0x1a9 skipped by `0x3f84e0` and the option group 0 = ids 0x1b4..0x1b6 skipped by `0x3f876c`, plus the minimap row moved up 65), which could have been summarised as "2 hidden rows". Not reachable by the pad in a useful way (it is the slide-pad walk style, no meaning with a pad).
2. FM1 (CONTROLLER-UI.md line 472): formation party panel "three framed member rows plus two empty rows" (touch picks only).
3. W4 (line 578): the invisible row under config page 3 (already fixed).
Same in 1.1.3? Candidate 1: YES. The 1.1.3 config page 0 builds the same four labels (ids 0x1a7..0x1aa from the same tables: start [423, 427, 432], group start [0, 2, 7], group end [2, 6, 8], y offset [0, 0, -65], identical to the 1.2.0 tables at file 0x31a0b4..) and the same option group ids 0x1b4..0x1b6 (value word `GC+0x191c8`, 1.2.0 +0x1a140), see item 1. Candidate 2: the 1.1.3 formation also builds 8 `JobsMenuMemberInfoItem` rows in one `JobsMenuItemListControl` (InitMenuItemCtrl case 1). Say so to the owner: "I could not pin down what was meant; the Control row exists in 1.1.3 exactly as in 1.2.0".

### Item 1: InitMenuItemCtrl config loop points. I (ids and tables V, patch addresses I)
InitMenuItemCtrl 0xd2a64. The config case (mode 2) builds, for page = `this[+0x28]`: the label loop, the page-0 meters / page-1 buttons, the option groups, the 3 page tabs. The 1.2.0 label-loop shape is the same: 1.1.3 label ids run `start[page] .. page*4 + 0x1aa` inclusive (1.2.0: `.. page*4 + 0x1ab` exclusive); page 0 = ids 0x1a7, 0x1a8, 0x1a9, 0x1aa. The 1.2.0 hook ("w21 = 0x1a8 -> 0x1a9 so the +1 lands on 0x1aa") therefore skips label 0x1a9 (the Control label). The earlier TSV note "label loop starts at 0x1aa, no Control row seen" was wrong: the start is table value 423 = 0x1a7.
Register map in 1.1.3 (asm 0xd2e3a-0xd2f90): loop id = **r4** (incremented at the loop top `adds r4,#1` at 0xd2e80; start-1 on entry), end id = [sp,#0x1c] (page 0: 0x1aa, page 1: 0x1ae, page 2: 0x1b2), y offset = [sp,#0x3c] (table [0,0,-65]), `this` = [sp,#0x28], back edge `b 0xd2e80` at 0xd2f90, id also pushed to r3 at 0xd2ec8 and saved at [sp,#0x4c] at 0xd2f14. The "E3 mode skip" test (`r5 + 1 == 0` -> id 0x1b0) is the same as 1.2.0 `IsE3Mode`.

| 1.2.0 site | role | 1.1.3 hook point | what to do there | conf |
|---|---|---|---|---|
| +0x85c 0x3f84e0 | id increment (w21) | **0xd2e80** (before `adds r4,#1`) | if page 0 (`[sp,#0x1c] == 0x1aa`) and r4 == 0x1a8 then r4 = 0x1a9 | I |
| +0x8b4 0x3f8538 | label ctor y (w6) | **0xd2ece** (before `adds r2, r2, r1`; r1 = yoff, r3 = id) | if page 0 and r3 == 0x1aa: r1 -= 65 (ctor call at 0xd2ef2, y is the stack arg [sp,#8]) | I |
| +0x900 / +0x914 0x3f8584 / 0x3f8598 | the label's text-less type-7 value frame (ctor `JobsMenuButton(7, id, -1, 0, ...)`) y | **0xd2f1e** (before `adds r0, r0, r2`, r2 = yoff just loaded at 0xd2f1c; id at [sp,#0x4c]); ctor call **0xd2f3c** | if page 0 and [sp,#0x4c] == 0x1aa: r2 -= 65 | I |
| +0xae8 0x3f876c | option group loop start (w8) | **0xd3338** (`cmp r1, r0`: r1 = [sp,#0x24] group start, r0 = [sp,#0x20] group end) | if page 0 (r0 == 2) and r1 == 0 then r1 = 1 (skips group 0 = ids 0x1b4..0x1b6, the Control Default / Slide / Fix buttons) | I |
| +0xba0 0x3f8824 | option button ctor y (w6) | **0xd33ac** (before `adds r2, r2, r1`; r4 = id) | if r4 == 0x1b7 or 0x1b8: r1 -= 65 (ctor call 0xd33c6, y stack arg [sp,#8]) | I |
| +0x638 / +0x7fc | list rect (already in TSV) | 0xd2c1c / 0xd2d50 | unchanged | I (earlier) |

The TSV rows for +0x8b4 and +0x900 / +0x914 currently hold 0xd33c6 / 0xd32a2, which are the OPTION-group ctor and the member-page frame; they should be replaced as above (the 1.2.0 addresses 0x3f8524-0x3f859b are the label loop).
Option-value word: `*(GC+0x191c8)` = the Control setting (1.2.0 +0x1a140; table in OFFSETS: BGM / SE / control / ... 0x191c0 / c4 / c8 ...). Also seen: meters (page 0) are JobsMenuHolizontalBar ids 0x1d1 / 0x1d2 (1.1.3 `this_03+0x98` = GC+0x191c0 / +0x191c4 value pointers; same ids as 1.2.0).

## Surprises
1. 1.1.3 is NOT hookless for keys: `getKeyEvent` exists and is called per frame from `MainScene::Run`, so the existing jni32.c stub is already the tick; Back is "return 2". And the held/trigger words App+0x18 / +0x1c are zeroed every frame by Run, so pulses must go in +0x20 / +0x24.
2. The Ghidra function sizes lie for ItemFunc (56 B, real ~4.2 KB), SaveSceneExec (474 B, real ~2.9 KB) and StartBattleMenuSkill (misses the Update call at 0x8a9f2): an LR-range table built from `functions.tsv` sizes would silently drop the Item list, the save list and the skill list. Also PurchaseScene::Exec is live (calls Update) in 1.1.3.
3. The config "Control" row is NOT absent in 1.1.3 (the TSV note said the label loop starts at 0x1aa): the tables and ids are byte-identical to 1.2.0; the label loop is a plain register-counter loop so the skip is one `r4 = 0x1a9` patch at 0xd2e80.

## Runtime checks for Worker M
1. SetKeyData (0xbb875): on a field frame, hold nothing: `App+0x18/+0x1c/+0x20/+0x24` all 0 on entry; press touch on the slide pad: `App+0x20` and `+0x24` get a direction bit (0x20000 up, 0x80000 down, 0x10000 left, 0x40000 right) BEFORE SetKeyData runs, `GC+0x16648` shows it for exactly one tick, `GC+0x16644` while held. Expect KeyTrigger bits 0x20000 etc.
2. Back: return 2 from `getKeyEvent` once on a menu screen: `App+0x1c == 0x400000` after Run's own store (0xd1dda), `GC+0x16648 & 0x400000` after SetKeyData, the menu closes / backs out.
3. A pulse written to `App+0x24 = 0x100020` in the field with the slide pad idle: the player talks to / opens the event in front (same as 1.2.0 field tap).
4. CalcDir R hook: with the stub returning 4 and `*r1 = 1.0` the player walks left; return 0 stops. Check that `JobsMenuSlidePad+0xb` / `+0x93` are 0 with no finger (the game's own answer is 0 then) and that the hook is only used when they are 0.
5. Update call-site classification: in the item list the Update caller LR is in [0xd7b20, 0xd8bc8) (call 0xd7d38); in the save list in [0xbcce4, 0xbd880) (0xbcd52); in the skill list 0x8a9f2 (+4|1 = 0x8a9f7). Log the LR set per screen once.
6. Pill ids: in a battle target select log `item+4` (id) of the buttons from `MenuWidget` list: -4 / -5 / -2 / -3 appear (icon `item+0x98` = 0xa3, y `item+0x20` = 233.0, w 64, h 40), the Back pill id 2 (type `item+0x94` = 3, x 500).
7. Back-attack: force a back attack (`--btl` flag poke): `BattleClass+0x7390 & 4` set, scene flipped, pill positions mirrored (never seen at run time so far).
8. `BattleClass+0x63c4` (state) = 5 after the pause button; `+0x7200` byte = 1 only in target select (DrawPlayerParamWindowTargetMode visible).
9. Dialog / purchase / save: `GC+0x48938` byte = 1 while a Yes/No dialog is up (state `+0x48940` 1 -> 2); `GC+0x48544` = 1 in a purchase scene (if reachable); `GC+0x48a58` = 1 in the save scene, `+0x48a7c` = mode (10 = Yes/No waiting?), `+0x48a88` flips 0 / 1 with the Yes/No cursor.
10. Config: open Config page 0: with hooks on, the labels show 0x1a7, 0x1a8, 0x1aa (no 0x1a9 "Control") and the Control option group is gone; the minimap label / value frame / buttons sit 65 px higher. Pages 1 / 2 unchanged.
11. Save list: compact rows: AddWidget rows 0x4e20..0x4e23 with h = SAVE_P, rows 0x4e24 / 0x4e25 added; SetScroll r2 = SAVE_P; DrawSaveSlot pitch r5 = SAVE_P: list scrolls and draws 6 rows.
12. Name entry: with the touch byte (`GetTouchInfo()+0x10`) forced to 1 once, the state goes 0 -> 1 and Java `createEditText("current name", 6)` is called; return isEditTextExec = 1 for a few frames, then 0 and getEditText = a <= 6 character string; the name must change.
13. Card game (`--map N:350`): `FieldClass+0xc354` > 0 while the card UI is up; with it set, MoveMainProcess writes no d-pad bits (host must hold the bit itself, B36).

## TSV change list (symbol, new v113, confidence) - for the orchestrator, NOT applied

Existing rows to update (new value and confidence; per-site rows keep "per site" notes):
```
off 0x6de8	0x63c4	V
off 0x6e0d	0x63e9	V
off 0x6e18	0x63f4	V
off 0x6e20	0x63f8	V
off 0x6e10	0x63ec	V
off 0x7c4c	0x7200	V
off 0x7de8	0x7390	V
off 0xe46c	0xc354	V
off 0xe468	0xc350	V
off 0x4d968	0x48544	V
off 0x4def0	0x48938	V
off 0x4def8	0x48940	V
off 0x4e0c8	0x48a58	V
off 0x4e0ec	0x48a7c	V
off 0x4e0e8	0x48a78	V
off 0x4e0f8	0x48a88	I
off 0xa8	per site: JobsMenuButton icon 0x98 (V); JobsMenuListControl cols 0x98 (V); MemberInfoItem member ptr 0x98 (V)	V
off 0xb8	per site: MemberInfoItem row hand 0xa0 (V); ListControl header 0xa8 (I)	V
off 0xb9	per site: MemberInfoItem blink hand 0xa1 (V); ListControl 0xa9 (I)	V
off 0x1a140	0x191c8	V
GameClass::UpdateSaveSceneMode()+0x150	0xcaaa8 (one loop call, hook scales y / h by k = r1 - 0x4e20)	I
GameClass::UpdateSaveSceneMode()+0x1b8	0xcaaa8 (same call)	I
GameClass::UpdateSaveSceneMode()+0x220	0xcaaa8 (same call)	I
GameClass::UpdateSaveSceneMode()+0x288	0xcaaa8 (same call)	V
GameClass::UpdateSaveSceneMode()+0x28c	0xcaabe (first instruction after the loop; r4 = menu)	V
GameClass::DrawSaveSlot(int, bool)+0x34	0xcbf20 (r5 = SAVE_P covers both)	V
GameClass::DrawSaveSlot(int, bool)+0xe0	0xcbf20 (same instruction)	V
MenuClass::InitMenuItemCtrl(int)+0x85c	0xd2e80 (r4 = id; page 0: 0x1a8 -> 0x1a9)	I
MenuClass::InitMenuItemCtrl(int)+0x8b4	0xd2ece (r1 -= 65 when r3 == 0x1aa, page 0); ctor 0xd2ef2	I
MenuClass::InitMenuItemCtrl(int)+0x900	0xd2f1e (r2 -= 65 when [sp,#0x4c] == 0x1aa, page 0)	I
MenuClass::InitMenuItemCtrl(int)+0x914	0xd2f3c (ctor of the value frame; same hook as +0x900)	I
MenuClass::InitMenuItemCtrl(int)+0xae8	0xd3338 (r1 = [sp,#0x24] group start: 0 -> 1 when r0 == 2)	I
MenuClass::InitMenuItemCtrl(int)+0xba0	0xd33ac (r1 -= 65 when r4 == 0x1b7 / 0x1b8); ctor 0xd33c6	I
FieldClass::SetTriggerKeyPush()+0x2a4	0xacf2e	V
FieldClass::SetTriggerKeyPush()+0x2ac	0xacf34	V
```
New rows (no 1.2.0 hookmap row yet; 1.2.0 side given):
```
fn_entry	GameClass::SetKeyData()  (1.2.0 0x3d8178)	0xbb875	V
patch_after_call	MainScene::Run() getKeyEvent (1.2.0 inside MainScene::Run before 0x3f69bc)	host stub java_call("getKeyEvent") = tick; Run entry 0xd1c91, CallStaticIntMethod call 0xd1da8	V
data	GC held / trigger / repeat / last / counter (1.2.0 +0x17544/48/4c/50/54)	0x16644 / 0x16648 / 0x1664c / 0x16650 / 0x16654	V
data	App held / trigger / held-in / trigger-in (1.2.0 +0x24/28/2c/30)	+0x18 / +0x1c / +0x20 / +0x24	V
fn_entry	JobsMenuSlidePad::CalcDir(float*)	0xedc2d (return r0: 1 up 2 down 4 left 8 right; *r1 = magnitude; this+0xb pressed, +0x93 active)	V
fn_entry	JobsMenuSlidePad::CalcSubDir()	0xee4cd (return r0: 10 / 9 / 5 / 6)	V
fn_entry	GameClass::DialogDraw	0xbe81d	V
fn_entry	GameClass::GetSystemMessage	0xc248d	V
struct_off	MenuWidget::Update callers (range table)	see item 2 (ItemFunc 0xd7b20-0xd8bc8, SaveSceneExec 0xbcce4-0xbd880, StartBattleMenuSkill 0x8a470-0x8aa74)	V
struct_off	MenuItem name pill ids / JobsMenuButton ids -2 -3 -4 -5	same ids, icon 0xa3 / 0xa1 at item+0x98	V
```
