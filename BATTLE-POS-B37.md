# BATTLE-POS-B37: where enemy positions come from, and how to shift them left (widescreen)

Worker B, 2026-12-08 (REQUEST B37). Static reading of `analysis/decomp/libjniproxy.c` plus a full `llvm-objdump` of the library (offset = Ghidra address - 0x100000; addresses below are the objdump / Ghidra-minus-0x100000 form, e.g. `0x39b4b8`). Data tables come from the extracted `form.bin`, `boot_data.dat` section 8, `mon<id>_<k>.dat` headers and `btlanm_sp.dat` (scratch only, not in the repo). Nothing was run.
V = read in code or data, I = inferred. The I claims are split into static / runtime checks at the end.

## 0. Short answer

- Enemy position has **one source**: the formation row `(enemy id, x, y, flag)` from `form.bin`, turned into `BTLACT+0x63c` (x) / `+0x640` (y) by `BattleClass::SetBtlEnemyParam` `0x39b1ac`. Everything else (sprite object, return-to-base moves, target cursor, hit rects, damage numbers, spell/hit effects, target picking) is derived from that base or from the sprite object that was copied from it. (V)
- The **one chokepoint** for a static x offset: the store at **`0x39b4b8`** (`str d0,[x26]`, x26 = BTLACT `+0x63c`, a pair `{x, y}` of ints). Add the offset to lane 0 there. (V mechanism.)
- Three things do **not** follow automatically and need their own hook: (1) absolute battle-script moves (two instructions, `0x38c790` and `0x38e518`), (2) the target hand's left clamp (`0x397930`, `max(6, ...)`), (3) the back attack mirror sign. Details in sections 3 and 5.

## 1. How an enemy gets its position (all V)

1. `LoadFormation` `0x3aba3c` reads the formation record of the current scenario (`form.bin` section = scenario `GameClass+0x19fe0`) and stores up to 8 rows at `BattleClass+0x6cf0 + i*0x10` = `{enemy id, x, y, flag}` (ints; `x`, `y` are the BE s16 of the row). Count at `+0x6cec`. `AddAppearEnemy` `0x39b168` (called from `FieldClass::ScriptEncount`) appends rows the same way.
2. The rows reach `SetBtlEnemyParam(this, BTLACT&, id, x, y, flag)` from exactly two loops: `InitBtl` (call at `0x383fc4`) and `InitBtlEnemyParam` `0x399a48` (call at `0x399a9c`). Enemy `i` is the BTLACT at `BattleClass + 0x2ae8 + i*0x840` (battler slots 5..12; party = slots 0..4 from `+0x1a8`).
3. `SetBtlEnemyParam` stores the raw row `x, y` into `BTLACT+0x63c/+0x640` (`0x39b258/0x39b25c`), loads the sprite (`SetBtlEnemyModel` `0x39a89c`), and then **adds half the sprite size**: `{x, y} += {w, h} * 0.5` using the sprite object's `+0xb0/+0xb4` (= the sprite control's size, `MtxAnmCtrl+0x40/+0x44`), converted back to int (`0x39b49c..0x39b4b8`). So after this step `+0x63c/+0x640` is the **centre** of the sprite box, and the form row `(x, y)` is its **top-left corner**.
4. `AppearBtlCharacter` `0x399f20` (enemy loop, reads `+0x63c/+0x640` at `0x39a254`) copies the base to the sprite object (`MtxObjCtrl` at `BTLACT+0x648`): `+0x1c/+0x20` (home) and `+0x28/+0x2c` (current, the one that is drawn). Enemies have **no entry slide** (only party members get the `+0x110` = 272 px slide-in). The object's draw position `+0xb8/+0xbc` is `+0x28 + offset(+0x34)` (`MtxObjCtrl::Exec/UpdateParam`).
5. Idle hover: `GetRebitetoPos` `0x38abbc` writes a bob into `BTLACT+0x644`; it is a y/depth wobble, no x.

What the point means:

| Sprite kind | Test | Object origin | Drawn box | Form row `(x, y)` |
|---|---|---|---|---|
| **Static picture** (almost all enemies, `mon<model>_<k>.dat`, monster record flag `+0x49 <= 0`) | `MtxAnmCtrl::Draw` mode 1: `DrawImageEx(-w/2, -h/2, w, h)` at the origin | centre of the picture | `x .. x+w`, `y .. y+h` where `w,h` = ICP header content size (texture `+0x38/+0x3c`) | **top-left corner** (V code; I that `+0x38/+0x3c` is the header's first two u16, V from `LoadTextureFromICPBuffer`) |
| **Animated character-type** (15 enemy ids, record flag `+0x49 > 0`, anim block in `btlanm_sp.dat` block 0 index `flag-1`) | mode 0: parts at `(px, py)` relative to the origin | `(x+16, y+24)` (the dummy 32x48 size is used for the centring) | 48x48 box around the origin: `x-8 .. x+40`, `y .. y+48` (union over all animations of those blocks: at most `x-8 .. x+56`, `y-8 .. y+60`) | the dummy-box top-left; the character is **centred** on `(x+16, y+24)` |

Animated enemy ids (all human-size story characters, V by walking `btlanm_sp.dat`): 48, 94, 294, 295, 296, 297, 298, 401, 426, 434, 464, 558, 559, 579, 627. All the big sprites are static pictures.

Consequence for a clamp: for a static sprite the **left edge is exactly the form x**, for an animated one it is `x-8`. A left shift needs no sprite width at all.

## 2. Is there one chokepoint? Who follows it? (V unless marked)

The base `BTLACT+0x63c/+0x640` has four writers: `SetBtlEnemyParam` (spawn), `SetPlayerBasePos` (party), `SetBtlPlayerParam` (+0x640, party) and the script opcode 0x53 (`BattleScriptExec`: `0x38c794/0x38c798` absolute, `0x38e3dc..0x38e430` relative). Everything below reads the base or the object.

| Consumer | Reads | Follows an offset added at `0x39b4b8`? |
|---|---|---|
| Sprite draw (`MtxObjCtrl::Draw` -> `MtxAnmCtrl::Draw`) | object `+0xb8/+0xbc` (copied from the base at battle start) | yes |
| Return to place after any action (`MoveBasePos` `0x391da8`, `MoveActionPos` `0x3a3bf8`, `ChrActionStart` `0x3a4d70`, `ChrActionAttack`, `ChrActionMoveBasePos` `0x3a7888`, `ChrActionEnd`) | base `+0x63c/+0x640` | yes |
| Damage numbers, status icons (`StatusDispDraw` `0x386f3c`), status animations | object `+0xb8 + 0xc4`, `+0xbc + 0xc8` | yes (they sit in the mirrored actor pass) |
| Target-select hit rects (`SelectTargetExec` `0x393434`) | object `+0x28/+0x2c` (centre), width `+0x64` (+4 or +40), height `+0x68`; mirrored `490 - x` | yes. Note static sprites: `+0x64/+0x68` = picture size; animated enemies: the dummy **32x48** (SetBtlEnemyModel stores 32.0/48.0) |
| Target cursor (hand) `DrawTargetCursor` `0x397850` | object `+0xb8`, `+0xb0` | position yes, **clamp no** (section 3b) |
| Target cursor step (`MoveEnemyTargetCursor` `0x3976c0`, `MovePlayerTargetCursor`) | base `+0x63c/+0x640` of enemies relative to the current target | yes (only differences between enemies) |
| `CheckEnemyPosition` `0x3919a4` (sets enemy `+0x248` "overlapped by another enemy") | enemy vs enemy boxes | yes (pure differences) |
| Spell / hit / weapon effects (`EffectPlay` `0x3980a0` and all `Play*Effect`, `BSC_SetEffect`) | the effect gets the source and target `MtxObjCtrl*` (`MtxEfcCtrl::SetBaseObj/SetTargetObj`); anchors kinds 1/2/5/6 read the object's `+0x1c`/`+0x64` (`MtxEfcData::CalcAnchorPosition` `0x36b500`) | yes for object anchors. Anchor kind 0 is the effect's own screen origin (not moved): see I-list |
| Death / return (`DeadBtlCharacter` `0x389d34`, `ReturnBtlCharacter`) | no position writes | n/a |
| Enemy shadow | none: no battle function references a shadow or ellipse (V: only `FieldClass` has shadow code) | n/a |
| Entry animation | none for enemies (V: `AppearBtlCharacter` sets `+0x28 = +0x1c` for the enemy loop) | n/a |

So the answer to "damage numbers, target cursor, spell effects, hit tests, death": all of them derive from the object / base and move with the offset. The two exceptions are the hand clamp and absolute script moves.

## 3. What does not follow

### 3a. Absolute coordinates in battle scripts (V mechanism, I for how many enemies)
`BattleScriptExec` `0x38c4ec` has two opcodes that take literal coordinates for the script's current battler:
- **opcode 0x50** (7 bytes: op, mode, x s16 BE, y s16 BE, speed byte): mode 0 = object home `+0x1c` + (dx, dy) (relative), mode 1 = `MoveBasePos`, mode 2 = `MoveActionPos`, **mode 3 = absolute (x, y)** (`0x38e518`: `scvtf s0,w23` x, `scvtf s1,w0` y). For an enemy (`BTLACT+0x14 == 1`) the new object position is also written back into the base `+0x63c` (`0x38e550..0x38e560`), i.e. a scripted enemy move is permanent.
- **opcode 0x53** (6 bytes: op, mode, x, y): mode 0 = base := current object pos + (x, y) (relative), mode 1 = party base + offset, **mode 2 = absolute base (x, y)** (`str w22,[x24,#0x63c]` at `0x38c794`, `w22` = x; then the object home is set from it at `0x38e444`).

For an enemy battler the literal is a field x and will land at the unshifted place unless hooked. Hook: add the offset to `w23` at `0x38e518` (opcode 0x50 mode 3 only; modes 0..2 are relative or base-derived) and to `w22` at `0x38c790` (opcode 0x53 mode 2), both only when the battler's `BTLACT+0x14 == 1` (enemy).
Candidates in the shipped data (heuristic byte scan of `bsc.dat`, both sides of the pattern, not a proper opcode walk, so I): category-0 (enemy-id) blocks: 51 `Baugauven` (opcode 0x50 mode 3 at (360,150) and 0x53 mode 2 (360,150)), 80 `Drake` (0x53 mode 2 (320,162)), 101 `Ceres` (0x50/3 (360,150)), 506 `Cocytus` (0x50/3 (360,150)), 578 `Chaos Elgo` (0x50/3 at (340,140), (350,200), and twice (-50,105) = run off the left edge), 633..637 `Gigantuar` (0x50/3 to (160,140) or (190,150), speed 15; these enemies are placed at x = -60 off screen and run in). Many of the (360,150) targets are probably party-side or attack-run destinations; which battler each acts on was not decoded.

### 3b. Target hand left clamp (V)
`DrawTargetCursor` places the hand at `max(6, objX - max(48, w)/2) + anim(0..3) - 14` (mirrored: `0x1e8 - x`), i.e. 14 px left of the sprite's left edge, but never left of field x = 6 (`mov w0,#6` at `0x397930` feeding `MATH_MAX`). A sprite whose left edge is below about 20 gets its hand pinned at x = -8. After a left shift this triggers for many more enemies. Lower the bound by the same room as the clamp (`6 - dx` or no bound; the hand is drawn with `DrawCursor`, no other clip seen).

### 3c. Back attack (V mechanism, I for the policy)
`BattleClass+0x7de8` bit 2 (back attack) mirrors the whole actor pass: `Flip(1)` + `Translate(-490)` in `BattleDraw` (axis x = 245), the mirrored hit rects use `490 - x` (`SelectTargetExec`), the member cursor `0x1ea - x`, and the target hand `0x1e8 - x`. Enemy positions themselves are unmirrored field coordinates. So an offset `s` added in field space moves the enemies **right** on screen during a back attack. If "left on screen" is wanted there, add `-s`; but the party is then on the left (field x 400..472 mirrors to 18..90, right edge about 114) and the widest enemies end at field x 360 (screen left edge 130): only about 16 px of gap, so I recommend **no shift in back attacks** (or shift right on screen).

### 3d. Party-side literals that look enemy-related but are not
- Party attack runs: no target-relative run exists in the code read; the party moves via script opcode 0x50 modes 0..2 relative to its own home/base, so they do not depend on enemy x (I: no other opcode reads another battler's position; the only readers of `+0x28/+0x1c` in `BattleScriptExec` are opcodes 0x15, 0x3d, 0x50, 0x53, 0xdc/0xdd, 0xe6).
- Escape (`BattleScaduleEscape` `0x391278`): the party runs to literal x = 680 (`0x442a0000`), past the 4:3 edge: with a wide view it is visible until 680 (cosmetic, not changed by an enemy offset).
- Victory (`BattleScaduleWin` `0x390560`) moves party members only.
- Intro: no camera or zoom centred on enemies. The fade-in zoom (state 1) scales only the background quad around its own centre (WIDESCREEN section 5).
- "All enemies" effects: no fixed centre point in the code; each effect is bound to objects (section 2). Effects with anchor kind 0 (see I-list) sit at the effect's own origin.

## 4. Enemy extents: tables

Method: all 16 `form.bin` sections walked (1887 formation records; formation 0 of each scenario is the party layout and has no enemy rows). 1872 records have at least one enemy; 5132 enemy rows over 636 distinct enemy ids; 621 static types, 15 animated. Widths and heights from the `mon<model>_<k>.dat` ICP headers (model = monster record bytes 56..57 BE, palette k = byte 58). Edges below are field coordinates (0..498 is the 4:3 battlefield; the screen shows `-dx .. 640+dx`).

**Formation x (row `x` = left edge of a static sprite):** all rows: min -100 (hidden join rows), -60 (Gigantuar), then 2, max 284 (row x), median row x 141. **Per formation** (visible rows only, flag bit0 = 0):

| | min | median | max |
|---|---|---|---|
| left edge `L` | -60 | 54 | 161 |
| right edge `R` | 0 | 288 | 360 |
| top | 1 | | (rows up to 400 are the off-screen Gigantuar entry, below) |
| bottom | 164 | 264 | 272 normal (outlier 652 = Gigantuar) |

Formations by left edge (`L < t`): `<0`: 5 (all scenario 15 Gigantuar f11..f15, x = -60 on purpose), `<8`: 6, `<16`: 12, `<24`: 57, `<32`: 155, `<48`: 667, `<64`: 1169 (of 1872). No formation's right edge exceeds 360, so a left shift never pushes anything toward the pane or the party by itself (the party's left edge is at field x >= 376).

Formations with `L < 16` (the only ones a margin of 8 or 16 could limit; all other formations have `L >= 15`):

| Scenario / formation | `L` | Enemies (x, y) |
|---|---|---|
| s15 f11..f15 | -60 | Gigantuar (-60, 124), scripted run-in (3a) |
| s5 f0 | 2 | Flamequine (2, 167) |
| s6 f100 | 8 | Gevaudan (8, 153), Repairer (34, 52), 3x Gevaudan |
| s11 f230 | 12 | Takuya (12, 98), Takayuki (92, 80), Taichi (172, 52), Tetsuya (252, 24); also the widest span (R = 360) |
| s1 f7, s2 f7 | 14 | Big Eye (14, 120), Ostrich, Big Eye, Ostrich |
| s10 f27 | 14 | Geo Armament (14, 59), Gustav, Trooper |
| s6 f18 | 15 | Needler (15, 140), Lycanthrope, ... |

**Widest sprites** (static pictures; all at form x 20..108; none is centred; none is wider than 270):

| Enemy (id) | Size w x h | Where (scenario / formation) | Form (x, y) | Box x range | Notes |
|---|---|---|---|---|---|
| Gigantuar (640) | 270 x 252 | s15 f18 | (72, 400) | 72..342 | y = 400 is below the 384 screen: scripted entry |
| Chaos Elgo (578) | 266 x 266 | s12 f13 | (20, 4) | 20..286 | left edge 20; scripts do absolute moves (3a); also hidden join rows Barbara/Freyr at x -100 (flag 1) |
| Baugauven (509) | 248 x 212 | s11 f10 | (72, 56) | 72..320 | |
| Omega Weapon (628..632, 639) | 248 x 256 | s15 f1..f5, f16 | (64, 24) | 64..312 | |
| Gehenna (515) / Dark Avatar (594) | 240 x 240 | s11 f15 (flag 1, hidden) / s12 f153 | (81, 22) | 81..321 | Imperio 188 x 260 at (107, 12) in s11 f15 |
| Nil (577) | 240 x 240 | s12 f12 | (40, 30) | 40..280 | |
| Asmodai (510) | 228 x 198 | s11 f11 | (76, 72) | 76..304 | |
| Emperor (517) | 205 x 256 | s11 f17 | (52, 12) | 52..257 | |
| Cocytus (454, 505, 506, 513) / Styx (511) | 200 x 212 / 200 x 206 | s9 f183, s10 f175/176, s11 f14 / s11 f12 | (80, 52) .. (100, 64) | 80..300 | |
| Nil Vata (575) | 192 x 264 | s12 f10 | (72, 5) | 72..264 | |
| Elgo (576, 641) | 192 x 243 | s12 f11 | (56, 18) | 56..248 | two rows, one hidden (flag 1) |
| Geo Armament (462) | 196 x 164 | s10 f26 / f27 | (158, 55) / (14, 59) | 14..210 | |

Width distribution of the 621 static types: median about 104, 358 types >= 100 px, 99 types >= 150 px, 20 types >= 200 px. Largest height 266. Because the boss pictures are 190..270 wide and start between 20 and 110, **a big boss's left edge is already near the 4:3 left edge**: the clamp (below) is what decides how far bosses can move.

## 5. Recommendation

Let `dx` = the host's widescreen margin in virtual units (per side): `dx = (384*aspect - 640)/2` (16:9 about 21, 21:9 about 128, 32:9 about 362; I from WIDESCREEN section 1 numbers). With the command pane anchored to the right edge the field spans `-dx .. 498+dx`.

1. **Offset** `s = clamp(k, 0, L_form + dx - m)` where
   - `k` = the requested left shift (a natural choice is `dx`, which keeps the leftmost enemy the same distance from the left screen edge as in 4:3; M may scale it);
   - `m` = minimum visible margin (8 px as asked);
   - `L_form` = the leftmost left edge of the formation = `min over rows of (x)` for static sprites, `(x - 8)` for animated ones (rows with enemy id 0 are party-slot rows, skip them). Row x alone is enough: the left edge of a static sprite is exactly the row x (section 1).
   Because `L_form + dx - m < dx` only when `L_form < m`, with `k = dx` and `m = 8` only the 6 formations with `L < 8` (listed above) are limited; with `m = 16` 12 formations. The Gigantuar formations (`L = -60`) get `s = 0` (they run in by script from off screen and should stay as they are).
2. **Apply** `s` as `x_base -= s`, i.e. `x_base += offset` with `offset = -s`, in one place: the `str d0,[x26]` at `0x39b4b8` of `SetBtlEnemyParam` (lane 0 of the pair; the clamp can be computed there from the rows at `BattleClass+0x6cf0` (count `+0x6cec`), which are still intact because `SetBtlEnemyParam` does not modify them). This also covers `InitBtlEnemyParam` (second caller). Everything in the section-2 table then follows (V mechanism).
3. **Also hook**: (a) `0x38c790` (opcode 0x53 mode 2) and `0x38e518` (opcode 0x50 mode 3), battlers with `BTLACT+0x14 == 1` only, add `offset` to the x register; (b) the hand clamp at `0x397930` (`mov w0,#6` -> lower bound `6 - dx`, or the equivalent of `6 - s` at most); (c) no shift (offset 0) when `BattleClass+0x7de8` bit 2 is set (back attack), or use `-offset` if a shift is wanted there; keep it consistent between (2) and (a).
4. **What needs nothing**: hit tests (rects come from the object each frame), damage numbers, status icons, effects bound to objects, target picking, `CheckEnemyPosition`, return-to-base. The `SelectTargetExec` background rect `(0,0,498,384)` must already cover `-dx..` (done for the gen 14 anchoring); an enemy shifted to x < 0 needs that rect widened or its own rect (priority = row id) is still hit first (its rect is registered at its own position, V).
5. Alternative not recommended: moving the sprite at draw time (a translate around the enemy objects only) leaves the damage numbers, status icons, effects and hit rects at the old place, because they read the object position, not the draw transform.

## 6. Claims not verified (I), split by who checks

### Static (orchestrator)
1. S1. The flags of the formation row: bit0 = "not on the field at start" (`SetBtlEnemyParam` sets HP 0 and a 0x4000000 status), bit1 = alternate model 0x42. Check how hidden rows (Barbara/Freyr x = -100, Gehenna in s11 f15, the second Elgo) become visible and whether they use `0x3d`/scripts (this decides whether hidden rows should be in `L_form`; the table above includes them only if no visible row exists).
2. S2. Proper opcode walk of `bsc.dat` to decide which of the 14 absolute-move candidates (3a) are real and which battler they move (the byte scan could include false matches); in particular Chaos Elgo (id 578), Gigantuar 633..637, Baugauven (id 51), Cocytus (506). Also whether any enemy script uses 0x50 mode 0 in a way that depends on the absolute field position (it is relative, so should be fine).
3. S3. Anchor kind 0 effects (`MtxEfcData::CalcAnchorPosition` case 0 = the effect's own origin): enumerate in `btlefc_sp.dat` / `feefc` which effects aimed at enemies use only kind 0 anchors (they would not shift with the enemies).
4. S4. `BattleClass+0x7de8` bit meanings (bit 0 = ?, bit 1 = ?, bit 2 = back attack mirror) and where they are set, to define "mirrored" exactly.
5. S5. Who calls `InitBtlEnemyParam` (second spawn path: reinforcements?), and whether `AppearBtlCharacter`'s enemy loop runs again for a reinforcement so the object follows the shifted base.
6. S6. Whether the 32x48 dummy size (touch rect size for animated enemies) is right, and the contents of `btlanm_sp.dat` blocks 7 and 8 (the only big boxes, 158x232 and 196x244; no monster record points at them, so presumably other users).
7. S7. The hit-rect width rule `slot index >= party count -> 4 else 40` in `SelectTargetExec` (what the "+0x1ac" field is) is cosmetic for this task.

### Runtime (M)
1. R1. Log object `+0x28/+0x2c` right after battle start for one static enemy and one animated enemy and compare with `row x + w/2` and `row x + 16` (confirms the centre convention and the ICP-size = displayed-size claim).
2. R2. After the `0x39b4b8` offset: damage numbers, status icons, target hand, tap targeting and a spell cast at a single enemy and at "all enemies" all line up with the shifted sprites (V mechanism, I that no consumer caches the old position).
3. R3. Bosses: s12 f13 (Chaos Elgo, left edge 20), s11 f10 (Baugauven), s15 f1 (Omega Weapon), s12 f153 (Dark Avatar), s11 f230 (Tetsuya group, L = 12, R = 360): left edge >= margin after the shift, scripted moves of Chaos Elgo (and Gigantuar s15 f11..f15) end where the hooks put them, no popping.
4. R4. Target hand with the clamp patched: s5 f0 (Flamequine, L = 2), s6 f100 (Gevaudan, L = 8).
5. R5. Back attack: confirm the sign (no shift vs mirrored shift), the party/enemy gap, hit rects.
6. R6. Reinforcement or hidden rows appearing mid-battle (flag bit0 rows, e.g. s11 f15 Gehenna, s12 f13 Barbara/Freyr) land in the shifted layout.
7. R7. Enemy flee/escape and victory poses look right with the wider view (party run to x = 680 is visible in wide views).

> Orchestrator check 12-09 (Capstone): 0x39b4b8 is `str d0,[x26]` after the fadd/fcvtzs of the (x,y) pair (base store, V); 0x397930 is `mov w0,#6` in DrawTargetCursor before the clamp (V).
