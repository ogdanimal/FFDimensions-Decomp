# CTRLUI-B39: battle command list size, row pitch and scroll hit-testing (Q74)

Worker B, 2026-12-08 (REQUEST B39). Static only: `analysis/decomp/libjniproxy.c` (offset = Ghidra address - 0x100000), Capstone on `orig/lib/arm64-v8a/libjniproxy.so`, job/passive/command tables from `orig/obb/boot_data.dat` via `tools/datafiles/ffddump.py` helpers (scripts in the scratchpad, not the repo). V = read in code or data, I = inferred. Nothing was run.

## 0. Address correction first

M's "JobsMenuListControl::Update 0x3f583c" is **not** the battle list. 0x3f583c is `JobsMenuItemListControl::TouchDown`, the class of the bottom-right drawer container (B32). The battle command list is a plain `JobsMenuListControl`; its functions are:

| Function | Addr |
|---|---|
| CalcTouchIndex | 0x3f40d8 |
| TouchDown / TouchMove / TouchUp | 0x3f4278 / 0x3f4398 / 0x3f45bc |
| Update (inertia, ease) | 0x3f46b0 |
| Draw | 0x3f4980 |
| SetScrollPosition | 0x3f5164 |
| SetFirstSelectID | 0x3f5234 |
| SetViewEnableItemID | 0x3f5344 |

(V: symbol list of the decompile.) Nothing in `JobsMenuListControl` hit-tests child widgets: the rows are plain 0x18-byte structs in the array at `+0xc8` (B32), not `MenuItem`s.

## Q74(a). How many commands can one character have

### Where the list comes from (V)

1. `GameClass::SetMemberCommandAbility` 0x3e664c builds the per-member list: count `u16` at member `+0x412`, ids as `u16` from `+0x414`. For each entry of the member's passive list (count `+0x310`, ids `+0x312`, up to 0x80) it takes the **passive record's command byte** (struct `+0x16` = passive body byte 6, `LoadPassiveAbility` 0x3deba4) and appends it when non-zero. Then it **always appends the fixed ids 2, 3, 4** (Item, Defend, Change; names from the command table, ids 2/3/4). The zeroed area `+0x412..+0x493` limits it to 63 entries.
2. `BattleClass::SetBtlPlayerAbility` 0x38bb80 copies the ids (non-zero, below 0x40) into `BTLACT+0x2b4` (-1 terminated, flag bytes at `+0x3b4` indexed by id). `CheckBattleMenuCommand` 0x3921f8 copies them to `BattleClass+0x6e84` and sets the count `+0x6e80`. Id array 0x6e84..0x6f83 = 64 ids, the usable flags follow at +0x6f84 (V). So **64 is the structural cap, 63 the real cap** of the source list; neither is reachable (below).
3. Nothing removes a command because another is present (V: no removal in these three functions; Item stays when W-Item is present, Attack stays beside the alternate attack, see below).
4. Confusion/berserk (`+0xc0` bit 30): the list is up to 4 random ability commands plus ids 3 and 4, so at most 6 (V code, I meaning).

### What feeds the passive list (V)

`SetMemberPassiveAbility` 0x3e5fdc adds, in order: passive 1 (command 1 Attack, always); the job's fixed passives (job body bytes 18..23, up to 6 ids); the member's ability slots (`+0x302` slot count, list at `+0x304`, up to 6 slots); five equipment passives (item body byte 6); and passive 3 (command 5 "F-Ability") when the member knows a spell of a matching type. `AddPassiveAbility` 0x3e6270 skips a passive whose id is already present and keeps only one passive per command id (the one with the larger `+0x18`, so White Magic LV1..LV8 collapse to one command 6).

- **Slot count** (`SetJobStatus` 0x3e0f90): job body byte 17 (2 for jobs 2..18, 4 for Freelancer id 1, 0 for jobs 13 and 19..32) plus 2 for Freelancer when its job level byte (`member+0xc5`) is above 19, plus 1 for each job-table entry of kind 3 (value 1) already reached; capped at 6 (V). Every job 2..18 except Memorist has two such entries, so a full job has **4** slots; Freelancer at job level 20+ has **6**.
- **Slot cost**: passive body byte 0 (struct `+0x10`) is how many slots a passive occupies (`IsSetMemberSlotAbility` 0x3e5950). Command passives that cost 1: Charge(8), Counter(10), Pilfer(11), Flee(12), Spellblade-seal(58), Jump(62), Blessing(70), Cover(74), W-Item(75), Provoke(78), Throw(82), Mind Wave(84) (12 of them; I for the English names, V for ids and Japanese names). Cost 2: Steal(14), Plunder(17), Summon(48), Dualcast(60), Elem. Resist(71), Elem. Boost(85) and every job-line magic/skill passive.
- **Equipment**: only items 498 (Auto-Crossbow) and 499 (Mermaid Harp) grant a command passive (110, command 49 "Attack" with a different action byte); items 638/639 are debug items (commands 43 and 42). V (scan of item byte 6 against passives with a command).

### Numbers (V from the data; reachability I)

Rows without any slot = 1 (Attack) + fixed job commands + 3. Jobs 2..18: 5 rows (single-command jobs: Warrior, Thief, White/Black/Summoner/Red mage, Ranger, Bard, Dancer, Knight, Ninja, Memorist) or 6 (two fixed commands: Monk, Dragoon, Dark Knight, Mentor, Genie). Freelancer: 4. Story forms 19..32 (no slots): 5..7, the largest being 7 (jobs 19, 29, 30: three fixed commands).

| Setup | Rows |
|---|---|
| Freelancer, no skills slotted | 4 |
| Typical job, no slot commands | 5 (6 with two fixed commands) |
| Typical mid/late game: job + 1..2 slot commands | 6..8 |
| Job with 2 fixed commands + 4 slots all cost-1 command passives | 10 |
| Freelancer level 20+, 6 slots all cost-1 command passives (no fixed) | 10 |
| either of the above + F-Ability (cmd 5) + Auto-Crossbow/Harp (cmd 49) | **12 = maximum** |

**Maximum = 12** (V for the rule, I that nothing else adds commands and that the F-Ability condition and a cost-1 loadout are all reachable; the 12 cost-1 passives belong to many different jobs, so it needs a lot of JP). With rows 5, 6, 7, 8 the list scrolls: at pitch 43 only 5 rows fit (below), so **every character with more than 5 rows needs scrolling, and the common 6-row jobs (Monk, Dragoon, Dark Knight...) already do.**

### The pitch formula 216/(g+5) (V)

`SetBtlPlayerCommand` 0x393e9c (Capstone 0x393f24..0x393f38): loads the global `s_ListRowCountAdj` through the GOT (0x55ca80 in Ghidra), adds 5 and divides the constant 216 (0xd8) with `sdiv`; the integer result becomes the float cell height `list+0xd4` (and half of it at `+0xdc`). Cell width `+0xd0` = 136.0 (0x43080000), half `+0xd8` = 68.0.

- **g = the int `s_ListRowCountAdj`** (dynamic symbol, `.bss` at 0x465138). It means "row count adjustment" and is read in 24 places (battle command list, skill/item list `StartBattleMenuSkill`, `InitTargetCursor`, `StartBattleMenuEquipChange`, `MenuClass::ResetWidget/DrawAbility/DrawEquip`), where the pitch or row count is (g+5) or (g+6) rows of a fixed-height pane.
- **Its value is 0 in this build**: a Capstone scan of `.text` finds no store to the symbol (neither via the GOT slot, checked at all 24 load sites with a forward scan for stores through the register, nor via `adrp`+`add`), it sits in `.bss`, so it stays 0 (V). The pitch is therefore 216/5 = **43 px**, the pane shows 5 rows.
- I: the name and the `+5/+6` users say it was a per-language/font row adjust that this Android build never sets (`IsSmallFontUseLanguage` only changes the font id at `+0xb4`). Runtime check below.

Viewport maths (V): list rect (498,54) 140x220; the clamp uses height-4 = 216; 5 rows = 215 px, so 5 rows fit exactly and a 6th row is cut. Scroll range per row count n: 0 for n <= 5; otherwise down to `216 - 43n` (n=6: -42, n=7: -85, n=8: -128, n=12: -300).

## Q74(b). Hit-testing with the scroll offset

**Yes, the tap lands on the right row (V).** Path:

1. `MenuWidget::Update` 0x4134a4, per item that is visible (`+0xc`) and touchable (`+0x14`): `local = touch - item+0x28` (`vector2::operator-` imported through the PLT, so I for the implementation but a plain subtraction by name and use). On the touch-down edge it checks `local` against the item rect grown by the margin (`+0x38/+0x3c`) with `IsPointIn(local, -m, -m, w+2m, h+2m)` and `(0,0,640,384)`, then calls the item's TouchDown (vtable +0x30) with `local`. This test is **item level and does not depend on the scroll**, which is right: the whole list rect stays tappable.
2. `JobsMenuListControl::TouchDown` 0x3f4278: `IsPointIn(local, 2, 2, w-4, h-4)`, then **`CalcTouchIndex(local)`** (0x3f40d8) and stores the row at `+0xfc` (pressed) and, in mode 0 (the default; `Initialize` sets `+0x18` = 0 and `SetBtlPlayerCommand` does not change it), also in `+0xf8` (selected) at once with SE 1, and arms the confirm flag `+0xe5`. So a battle tap **selects and confirms on the first tap** (no first-tap-selects, unlike style 1/2).
3. `CalcTouchIndex` (Capstone, 0x3f4110): `v = local - (list+0x50, list+0x54)`, column = `floor(v.x / cell_w(+0xd0))` clamped to the column count `+0xa8` (1), row = `floor(v.y / cell_h(+0xd4))` which must lie in `0..rows(+0xa4)-1`, index = column + columns * row. **This is where the scroll is applied** (the offsets are <= 0, so `local - offset` is the content coordinate). It also returns the "inside the cell's inner rect" flag stored at `+0x109`.
4. `TouchMove` 0x3f4398: after the touch moved 18 px it sets the drag flag `+0xe6`, recomputes `+0xfc` with `CalcTouchIndex` and adds the finger delta to `+0x50/+0x54`, clamped to the same range; it keeps the delta as inertia in `+0x40/+0x44`. `TouchUp` 0x3f45bc confirms only when not dragged (`+0xe6` == 0), `+0xe5` set, `+0xf8` >= 0, `+0xfc` == `+0xf8`, the row's enabled byte (`+0xc8` row byte 0) non-zero and `+0x109` set; it then calls `MenuWidget::SetResultParam(widget, 1, list+8 (= 3), row)`, the same result `BattleMenuMain` 0x39410c reads (B32).
5. `Update` 0x3f46b0 (each frame): adds the inertia to the offsets, clamps to `[range, 0]`, decays the inertia by 0.8 per frame, and, when `+0x114` is set (by `SetViewEnableItemID`), eases the offsets toward the target at `+0x118/+0x11c` (step clamp(|delta|/4, 8..48) px per frame).
6. `Draw` 0x3f4980: row y = `+0x54 + row * cell_h`; a row is drawn when its bottom is >= 0 and its top <= h-4; scissor (w-4, h-4). Also draws **blinking scroll arrows** when `+0xb0` (default 1 from `Initialize`, the battle list does not clear it): an up arrow (icons 6/7 by frame) at top centre when `+0x54` < 0 and a down arrow (icons 4/5) at bottom centre when `+0x54` is above the minimum. So the original already shows that the list scrolls (V; I that it looks right at this size).

The 0x3f583c / `JobsMenuItemListControl` hit test is a different class (drawer; its child buttons are real `MenuItem`s, hit in widget space), irrelevant to the command list.

### Keypad up/down (V: none in the original; mechanism for the host)

- `BattleMenuMain` 0x39410c contains no key reads at all (no `Key*` call), and `BattleMenuExec` 0x3861d8 only tests `KeyTrigger(0x82)` for "next character" (B32). **No keypad movement exists in the original**, so there is nothing that "keeps the selection in view" for keys.
- The closest original behaviour is the **vertical swipe** (> 20 px, `BattleMenuMain`): `+0xf8 = clamp(+0xf8 +/- 1, 0, +0xc0-1)`, SE 1, `MenuWidget::ResetSelectState`, then **`SetViewEnableItemID(list, row)`** 0x3f5344. That function (V) computes the row's top in view space (`+0x54 + row*cell_h`); if the top is negative it targets `offset - top` (row at the top edge); if the bottom passes the viewport height (220) it targets `offset + (216 - bottom)` (row bottom at 216); then clamps and sets `+0x114` so `Update` eases there. This is the minimal "bring into view" and the right call for a host key handler.
- `SetFirstSelectID(list, row)` 0x3f5234 is called only at menu start in `BattleMenuExec` (remembered command, `GameClass+0x1a158` == 1) and sets `+0xf8` itself. It does not do minimal scrolling: it sets the offset **immediately** (through vtable +0x70, which I take to be `SetScrollPosition`) to put row `int(row / (w/cell_w))` at the top, with w/cell_w = 140/136 = 1.029, so rows 1.. are shifted by one (row 5 scrolls as if row 4: Capstone 0x3f52d8..0x3f5308), then the clamp applies. Its first guard `(-1 < p) || (p < +0xc0)` is always true, so it never rejects. For rows 0..4 of a short list nothing moves; for a 6+ row list the remembered command can start with the list already scrolled.
- Host key recipe (I until run): on up/down set `+0xf8`, call `ResetSelectState` on the widget and `SetViewEnableItemID(list, row)`; confirm by the existing result write (B32 Q32). Writing only `+0xf8` highlights but does not scroll.

## Q74(c). M's field list: confirm or correct

| M's claim | Verdict |
|---|---|
| Pane is a `JobsMenuListControl`, rect (498,54,140,220) from 0x6fbb0 | **V**: the four floats at file 0x6fbb0 are 498, 54, 140, 220 (copied to `+0x28`/`+0x30`). |
| Scroll offset `+0x50/+0x54` clamped by 0x3f5164, viewport `+0x30/+0x34`, cell `+0xd0/+0xd4` | **V, refined**: offsets are <= 0; range x `[min(0, -cell_w*(cols - w/cell_w)), 0]`, y `[min(0, -4 - cell_h*(rows - h/cell_h)), 0]` = `[min(0, 216 - 43*rows), 0]`. The same clamp also runs in `Update` every frame and in `TouchMove`; `SetScrollPosition` is one of four sites. `rows` is `+0xa4` (= count here), not `+0xc0`. |
| SetFirstSelectID 0x3f5234 "scrolls the selection into view" | **Corrected**: it top-aligns (jumps, off-by-one quirk above), it is not minimal. The into-view call is `SetViewEnableItemID` 0x3f5344 (eased), which is what the swipe uses. |
| Row count `+0xc0`, selected `+0xf8` | **V**. Also `+0xa4` = rows (set to the count by `SetBtlPlayerCommand`), `+0xa8` = columns (1), `+0xfc` pressed row, `+0x104` last confirmed, `+0x18` select mode (0). |
| Draw 0x3f4980 culls to the viewport | **V** (see Q74(b) 6), plus the scroll arrows at `+0xb0`. |
| `SetBtlPlayerCommand` 0x393e9c: pitch = 216/(g+5), sdiv at 0x393f38 | **V** (Capstone). g = `s_ListRowCountAdj`, 0 in this build, pitch 43. |
| Command id array at `BattleClass+0x6e84` holds up to 64 | **V** (64 slots before the flag bytes at +0x6f84); the member list is capped at 63 and in practice <= 12. |
| "JobsMenuListControl::Update 0x3f583c" | **Corrected**: that address is `JobsMenuItemListControl::TouchDown` (drawer). Battle list Update is 0x3f46b0, and Update does no hit-testing. |

## I claims left

Static (orchestrator):
1. `vector2::operator-` (PLT 0x437eb0, imported) is component-wise `a - b`: names and use in `MenuWidget::Update` and `CalcTouchIndex` say so; the body lives in another library (check the symbol in the import table if it matters).
2. The English names of the cost-1 command passives and ids 2/3/4 = Item/Defend/Change: read from Japanese table strings and from `BattleMenuExec` order; confirm against `system_message`/English text if the doc quotes them.
3. Command 5 "F-Ability" rule: `SetMemberPassiveAbility` adds passive 3 when some learned spell's type byte (magic body `+0x10`) has its bit in command 5's mask (struct `+0x20`; not mapped to body bytes). Map `LoadCommandAbility` 0x3de9a0 and list which learnable spells set it, to say how early cmd 5 appears.
4. The 12-cost-1 loadout needs spells/passives from many jobs: the JP table (job body entries kind 1) would give the earliest realistic maximum; not computed.
5. `SetFirstSelectID` calls vtable slot +0x70; confirm it is `SetScrollPosition` (vtable of `JobsMenuListControl`).
6. Two Attack rows (ids 1 and 49) with Auto-Crossbow or Mermaid Harp, and Item + W-Item both present: V that code does not merge them, I that the UI shows both labels (command 49 text is the same word with a trailing full-width space).
7. Confusion list size 6: the random list is `min(GameClass+0x21528, 4)` passives; confirm what the +0x21528 table holds.

Runtime (M):
1. Print `*s_ListRowCountAdj` (0x465138) at battle start: expect 0; and `list+0xd4` after `SetBtlPlayerCommand`: expect 43.0; `+0xc0`/`+0xa4`/`+0xb0` for a 6-row job.
2. With a 6+ row character (Monk or Dragoon with a skill, or a Freelancer with slotted commands): confirm the 6th row is cut and the blinking down arrow shows at the bottom of the pane.
3. Touch the 6th row after a drag scroll: confirm it selects/confirms the right command (result 1/3/row), and that a first tap confirms at once (mode 0).
4. Host key path: set `+0xf8`, `ResetSelectState`, `SetViewEnableItemID(list,row)` for rows 0..N: confirm the list eases so the row is fully visible at both ends (watch row 4/5, where bottom = 215 vs 216).
5. Remembered-command option (`GameClass+0x1a158` == 1) with a command in row 5+: confirm the jump scroll leaves the highlighted row on screen (the off-by-one quirk).
6. Equip Auto-Crossbow or Mermaid Harp: count and read the rows (Attack twice?).
