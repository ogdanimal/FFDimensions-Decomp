# 1.1.3 controller-UI port, two questions (worker B49, 12-09)

Static only: Capstone (Thumb) over the whole of 1.1.3 JobsMenuListControl::Draw (0xcff30..0xd0800) + Ghidra C of both versions. V = same access
seen in both versions, I = inferred. 1.1.3 addresses are vaddrs with the Thumb bit cleared. Float math is soft-float: `bl 0xff1fc` = __mulsf3,
`0xff20c` = __addsf3, `0xff28c` = __floatsisf, `0xff33c` = __fixsfsi; DrawMoveCursor is the thunk `bl 0x1064bc`.

Orchestrator check (12-09): Capstone of 0xd0620..0xd0632 and 0xd0700..0xd070e confirms the instruction flow and the DrawMoveCursor call at 0xd0706.
hookmap row 0xd0624 -> 0xd062a applied.

## Q1. The list hand (JobsMenuListControl::Draw 0x3f4980 / 1.1.3 0xcff30)

Answer: the 1.1.3 site is **0xd062a** (`cmp r0,#0` after `ldrb r0,[r6,#0xa1]`), not 0xd0624. Confidence **V** for the structure, **I** for the exact hook point.
Hook there (the 1.2.0 hook overrides w8 at the `cbz w8` instruction; the 1.1.3 flag is in r0 and is tested by the `cmp` at 0xd062a, so set r0 = 1 *before* that cmp
executes, i.e. hook at 0xd062a with the instruction not yet run; a hook at 0xd0624 cannot work, `ldrb` overwrites r0 and r6 is not loaded yet).

| item | 1.2.0 | 1.1.3 |
|---|---|---|
| hand-flag test | 0x3f4f8c `cbz w8` (w8 = `this[0xb1]`, x20 = this) | 0xd0624 `movs r0,#0xa1`; 0xd0626 `ldr r6,[sp,#0x54]` (r6 = this); 0xd0628 `ldrb r0,[r6,r0]` (= this[0xa1]); **0xd062a `cmp r0,#0`**; 0xd062c `beq 0xd0710` |
| `this` | x20 | r6 here (also `[sp,#0x54]`, and r4 inside the hand block) |
| hand row | x24 (and local iVar21) | stack slot **`[sp,#0x68]`** (int, init -1) |
| hand column | `[sp,#0x40]` (local_c0) | stack slot **`[sp,#0x64]`** (int, init -1) |
| draw call | `GameClass::DrawMoveCursor(g, x, y, frame)` | **`bl 0x1064bc` at 0xd0706** (return address 0xd070a; then `bl 0x102ddc` ResetScissor) |
| call args | x = this+0x50 + col*this+0xd0; y = this+0xd4*0.5 + (int)(this+0x54 + row*this+0xd4) - 16; frame this+0x110 | r0 = `***g_myApplet` (3 derefs of the pc-literal GOT slot at 0xd06fa); **r1 = x** = `[sp,#0xd4]` = int(this[0x44] + col * this[0xb8]) (stored at 0xd06c2); **r2 = y** = int(h*0.5 + float(int(this[0x48] + row * this[0xbc])) + -16.0) (0xd06de..0xd06ee; -16.0 = literal 0xc1800000 at 0xd0818); **r3 = frame** = this[0xf8] (0xd06f6/0xd06f8) |
| scissor | SetScissor(this+0x28-32, this+0x2c, this+0x30-4, this+0x34) around it | SetScissor via `bl 0x10450c` at 0xd067e, same rect (x-32), ResetScissor 0xd070c |

Field map 1.2.0 -> 1.1.3 (all V against B47's list map): hand test +0xb1 -> +0xa1, x origin +0x50 -> +0x44, y origin +0x54 -> +0x48, cell w +0xd0 -> +0xb8,
cell h +0xd4 -> +0xbc, frame counter +0x110 -> +0xf8, cols +0xa8 -> +0x98, rows +0xa4 -> +0x94, selection +0xf8 -> +0xe0, MenuItem mode +0x18 -> +0x14.

How 1.1.3 picks the cell (V): outer loop var = row ([sp,#0xac], bound this[0x94]), inner = col ([sp,#0xd0], bound this[0x98], loaded 0xd00c8);
cell index = row*cols + col ([sp,#0xc8], 0xd04c2..0xd04c6). Per cell (0xd0264..0xd0280): `cmp cellindex, [[sp,#0x5c]]` where `[sp,#0x5c]` = this+0xe0 (0xd00ec/0xd00ee), the
**selection field +0xe0** (1.2.0 +0xf8; 1.2.0 `iVar16 == this[0xf8]`). Equal: row slot = current row, col slot = current col; not equal: keep the previous values. After the cell
(0xd04b4..0xd04ba) they are committed to `[sp,#0x64]` (col) and `[sp,#0x68]` (row). So with selection -1 (command list opens at -1) the slots stay -1 and the hand sits at cell -1, exactly the 1.2.0 note.
(The mode-2 branch compares against another field, 1.2.0 +0x100; 1.1.3 `[sp,#0x30]` = this+0xe8, I; not needed for the host hand.)

Host hook for 1.1.3 (I): at 0xd062a, if padui_list_hand(this=r6, &col, &row): `r0 = 1; [sp+0x68] = row; [sp+0x64] = col`. `this` = r6, **not** r0 (r0 is the flag).
padui_list_hand's `cols` read must use this+0x98 (1.2.0 +0xa8, V).

Runtime checks for M:
- Command list (battle, party turn): at 0xd062a read `[r6+0xa1]` (expect 0), `[r6+0xe0]` (-1 on open), `[r6+0x98]` cols, `[r6+0x94]` rows; after the hook write, `[sp+0x64]`/`[sp+0x68]` = focus col/row and the hand drawn at x = this[0x44] + col*this[0xb8], y ~ this[0x48] + row*this[0xbc] + this[0xbc]/2 - 16.
- A select-list (StartMessageSelect, any shop/yes-no list): `[r6+0xa1]` = 1 and `[r6+0xe0]` = highlighted index; `[sp+0x68]` = idx / cols, `[sp+0x64]` = idx % cols at 0xd062a.
- Watch for r6 changing: confirm r6 == `[sp+0x54]` at the hook.

## Q2. The item list (JobsMenuItemListControl)

Correction to the question: JobsMenuItemListControl has **no row records**. The "rows at +0x8, stride 0x18" in padui.c (CUI_LIST_C8 / CUI_ROW_STRIDE / CUI_ROWS_8) belong to
**JobsMenuListControl** (the select/cell list): rows array +0xc8, 0x18 stride, string pointer at record +8, count +0xc0 (1.1.3: +0xb4, stride 0x14, string +8, count +0xb0; B47, Create V).
The item list holds an array of child MenuItem pointers.

| field | 1.2.0 | 1.1.3 | conf | evidence |
|---|---|---|---|---|
| child array pointer | +0xb0 | **+0xa0** | V | Create 0x3f5604 `this[0xb0] = operator_new__(n*8)`; 1.1.3 Create 0xd0c94 `this[0xa0] = operator_new__(n*4)`; Release, CalcTouchIndex, TouchDown, Draw (0x3f6124 / 0xd156c) walk it |
| child stride | 8 (pointer) | **4** (pointer) | V | same code: `array + i*8` vs `array + i*4`; entries are MenuItem pointers, no row struct |
| child count | +0xac | **+0x9c** | V | Create stores param_1 (`this[0xac]` / `this[0x9c]`); Draw loop bound both |
| selection index | +0xec | **+0xc8** | V (confirms B48) | TouchDown 1.2.0 `uVar6 == this[0xec]`, `this[0xec] = this[0xf0]`; 1.1.3 TouchDown 0xd0e14 `iVar3 == this[200]`, `this[200] = iVar3`; Initialize: +0xec = 0 / +200 = 0 beside -1 at +0xe8 / +0xc4 and +0xf0 / +0xcc; TouchMove/TouchUp read +200 as the active index |
| active child pointer | +0xe0 | +0xbc | V | SetActiveItem 0xd0fa4 (1.2.0 same loop): loops the array, sets child flag, stores the active child pointer (1.1.3 `this[0xbc]`) |
| child enabled/visible bytes | +0xc / +0xd | +8 / +9 | V | MenuItem map (B47); padui `itemlist_children` reads these |
| child rect | +0x28..0x34 | +0x1c..0x28 | V | MenuItem map |
| scroll origin | +0x50 / +0x54 | +0x44 / +0x48 | V | MenuItem map; Draw 0xd156c / Update use +0x44/+0x48 |

Note SetActiveItem(i) in 1.1.3 does NOT write +0xc8; it only sets the child flag byte (child +0xb) and +0xbc (so "writing selection does not move ItemFunc's hand" carries over, I).

Runtime checks for M (Item menu, use-on-member list, or the field/battle party list): read `*(this+0x9c)` = member count (1..4/8), `*(this+0xa0)` = array pointer,
`*(arr + 4*k)` = child pointers (nonzero for the visible members), `[child+8] != 0` for visible; `*(this+0xc8)` = -1 or 0 before a tap, = tapped index after the first tap on a member.
Expected: count equals the Create argument (1.2.0 has two callers, Create(4) and Create(8); not matched to scenes here, so just compare the read count with the child pointers that are nonzero).
