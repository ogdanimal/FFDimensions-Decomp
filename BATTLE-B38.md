# BATTLE-B38: where the back attack is decided, and how hidden formation rows join

Worker B, 2026-12-08 (REQUEST B38, answers M's Q71 and Q72). Static reading of `analysis/decomp/libjniproxy.c`, the full objdump (`scratchpad/b37/all.dis`), `boot_data` sections 1 (magic) and 3 (commands), `form.bin` and a walk of every `bsc.dat` block with the validated opcode lengths of B21 (`scratchpad/b21/walk.py`). Nothing was run. V = read in code or data, I = inferred. Addresses are objdump form (Ghidra - 0x100000).

## 0. Short answers

- **Q71.** The back attack is decided in `BattleClass::InitBtlStatus` `0x399ac8`, which `InitBtl` calls at `0x383fe4`, **after** the `SetBtlEnemyParam` loop (`0x383fc4`) and before the formation init scripts and `AppearBtlCharacter` (`0x3840c8`). Nothing earlier exists: the roll needs the enemy levels, which `SetBtlEnemyParam` stores. Bit 2 of `+0x7de8` is final when `InitBtlStatus` returns. Cleanest hook for M: **do not shift at `0x39b4b8`; apply the shift once, in a hook right after the `bl InitBtlStatus` at `0x383fe4`** (the next instruction), skipped when `+0x7de8` bit 2 is set. (V for the order and the roll; I for the hook being enough, see 1.5.)
- **Q72.** There is no generic "join" rule. Hidden rows (flag bit0) stay at HP 0, flagged KO, and are **not** counted for the battle end. The only mechanism that makes any of them visible is a **boss script that moves and shows them** (`opdc` = show). The one found in shipped data: Chaos Elgo (id 578) block, the phase that starts at m4 offset 2023, entered when its battle-script variable `var3[0x20] == 4` (its 4th AI pass) and flag `flag2[0x20]` is clear. Barbara (579) and Freyr (627) then fly to (340,140) and (350,200). They are scenery: they stay KO'd and cannot be targeted. Every other hidden row in the data (Gehenna 515 included) is **never referenced by any script**. See 2.
- **B37's 14 candidates:** the Chaos Elgo ones are real **enemy** moves (they move Barbara/Freyr, not Chaos Elgo). The Baugauven (51), Drake (80), Ceres (101) and Cocytus (506) ones move a **party guest** (search kind 1, party id 8, 9, 18), not an enemy: **no hook needed**. Gigantuar 633..637 and Elgo 576 move themselves. See 3.

## 1. Q71: the roll, the field, the order

### 1.1 Order inside `InitBtl` `0x383e2c` (V, read in order)

1. `InitBtlPlayerParam`.
2. Enemy loop: `SetBtlEnemyParam` per formation row (call `0x383fc4`), sets `BTLACT+0x63c/+0x640` (the `0x39b4b8` store).
3. **`InitBtlStatus`** (call `0x383fe4`): the roll below. Then `if (+0x7de8 & 6) +0x7e80 = +0x7e00`.
4. Background load; **formation init script** (only if `BattleClass+0x8bc0 > 0`: `StartBattleScript(mode 0)` for every battler slot, run at once by `BattleScriptExec`). All scripts of mode 0 (`m0`) of the battlers run here, including Gigantuar's absolute run-in.
5. `AppearBtlCharacter` (call `0x3840c8`): copies base to object (`0x39a254`), `CheckEnemyPosition`, `SetStartATB` (reads the bits), `+0x6dfc = ((+0x7de8 & 7) == 0)` (V).
6. `+0x7de8` is cleared only in `EndBattle` `0x384b80` (V, the only plain store; the others are `|=` in the roll and `BSC_SetFlag` case 5).

`InitBtlEnemyParam` `0x399a48` (the second loop of B37) has **no caller** in the binary: no `bl`/`b` to it, no PLT use; the only data word is its dynamic-symbol value (V). Only `InitBtl` spawns enemies in this build.

### 1.2 The roll (V code; the names are I)

Inside `InitBtlStatus`, after averaging: `E` = average of enemy `BTLACT+0x28` (the "level" word, set by `SetBtlEnemyParam`, min 1), `P` = average of party `+0x28` over the active party (min 1), `S` = any enemy has `+0xa4 != 0` (`bVar1`; meaning not known).

- The roll runs only if `!S` and `(+0x7de8 & 0xf) == 0` (so a bit preset by a script, see 1.4, skips it).
- `t = max(0xe1, ((P - E) >> 2) + 0xef)` (arithmetic shift of the signed difference).
- `r1 = Rand(256)`, then:
  - `r1 < t`: if `r1 > 0xdf` set **bit 0**, else nothing (normal battle).
  - `r1 >= t`: `r2 = Rand(256)`. If `r2 < 0xbf`: set **bit 1**, then for each active party member whose member field `+0x158 > 0` (member = `BTLACT+8`): `Rand(100) < +0x158` clears bit 1 (first success ends the loop). If `r2 >= 0xbf`: set **bit 2** (back attack), then the same with member field **`+0x15c`** clearing bit 2.
- Hence `--force-back` (both `Rand(256)` = 255) gives bit 2 only if `t <= 255`, i.e. `P - E < 68` (about); with a party 68 or more levels above the enemies `r1 = 255 < t` falls in the "bit 0 / normal" branch (I: arithmetic only, V formula). A party passive in `+0x15c` can still clear the forced bit.
- Bit meaning (I from `SetStartATB` `0x49a3xx`, `AppearBtlCharacter`, `BattleDraw`): bit 0 = preemptive strike (party ATB full, enemy ATB size doubled), bit 1 = enemy ambush (enemy ATB full, party ATB 0), bit 2 = back attack (mirrored actor pass; party `+0x248` row flag inverted in `AppearBtlCharacter`; no party slide-in for any of bits 0..2, V: `(+0x7de8 & 7) == 0` gate at `0x39a2xx`).

So the **field** that holds the decision is `BattleClass+0x7de8` bit 2 itself, written at the end of `InitBtlStatus` (`|= 4` at `0x399d..`, `&= ~4` on a passive success). There is no earlier copy.

### 1.3 Why M saw bit 2 = 0 at `0x39b4b8`

Because `InitBtlStatus` had not run yet (step 3 comes after step 2). V by order.

### 1.4 Other writers of `+0x7de8` (V)

`BSC_SetFlag` `0x3a9bb4` case 5 with `param & 0xf000 == 0` sets/clears bit `param & 0x1f` of `+0x7de8` (script opcode `07 05 idx_hi idx_lo val`). It can only run from a battle script, i.e. in step 4 (init scripts) or later, so it can also flip bit 2 **after** the roll. No shipped init script was found to do so for bit 2 (`m0` of Chaos Elgo writes bit 8 and the `+0x7dec` flags only; I, from a short look, not a full scan). Treat bit 2 as final after step 4 if you want to be safe, but the `AppearBtlCharacter` copy (step 5) is the first place that depends on it for position.

### 1.5 Where to apply or undo the shift (answer)

Recommendation: the hook **after `bl InitBtlStatus` at `0x383fe4`** (code address `0x383fe8`, still before step 4):

- loop over the `+0x6cec` enemy `BTLACT`s (base `BattleClass+0x2ae8 + i*0x840`, stride 0x840; rows at `+0x6cf0 + i*0x10` are still intact); if `(+0x7de8 & 4) == 0`, add the offset to the int at `BTLACT+0x63c`; clamp from the rows exactly as in B37 section 5.
- Remove the add at `0x39b4b8` (or leave it as pure bookkeeping if M prefers "shift there, undo here": undo = subtract the same per-enemy value in the same hook; the base is untouched between).
- Nothing reads `+0x63c/+0x640` between `0x39b4b8` and this hook: V by a scan of the instruction ranges `InitBtl` `0x383e2c..0x384164` and `InitBtlStatus` `0x399ac8..0x399f20` for the offsets (`0x63c`, `0x640`, `0x3124`, `0x3128`); the code inside `InitBtlStatus` calls only `Rand`/`MATH_MAX` (V from the decompile). The callee `SetBtlEnemyParam` itself reads it back only to add the half-size (that is the `0x39b4b8` store).
- Why not undo later: after step 4 the base may have been **rewritten by a script** (Gigantuar `m0` absolute run-in: opcode 0x50 mode 3, 0x53 mode 2 rewrite `+0x63c`, V in B37), and `AppearBtlCharacter` (`0x39a254`) copies the base into the object (home `+0x1c`, current `+0x28`), so an undo there would add the offset to a position the script already chose. With the hook at `0x383fe8`, both the B37 script hooks (`0x38c790`, `0x38e518`) can simply test the same bit (it is final by then).
- `AppearBtlCharacter` does not run again for any enemy (only `InitBtl` calls it, V: one call at `0x3840c8`), so no reinforcement path re-reads the base. I: `AddAppearEnemy` (from `ScriptEncount`) only appends rows before `InitBtl`.

## 2. Q72: how hidden rows join

### 2.1 What "hidden" is (V)

`SetBtlEnemyParam`, flag bit0 set: `BTLACT+0x30` (HP) = 0, `+0xbc |= 0x4000000` (marker bit 26 of the status word), and for enemies `+0xb4 |= 0x80` (the KO/gone bit) and the sprite object's draw byte `+0x8e` = 0 (hidden) for static sprites, animation id 9 for animated ones. The visible-enemy counter `+0x7e00` is not incremented. `CheckBattleEnd` `0x388ff0` counts a battler only if `(+0xb4 & 0xc0) == 0`, so hidden rows never keep the fight going and the battle ends when the visible enemies are gone.

### 2.2 The paths that could make a hidden enemy alive (V, all of them)

| Path | Verdict |
|---|---|
| `ReturnBtlCharacter` `0x39c23c` (clears `+0xb4` bit 7, `+0x7e00++`, starts action 0x16 = `EneActionReturn`, which only turns the draw byte on) | callers: `RecallHideEnemy`, `ReflectionDamageOne` `0x3a2904`, `ChrActionMagicUse` `0x3a6a34` only. |
| `RecallHideEnemy` `0x3a1f04` (rows with bit7 and marker bit 26: HP = max, `ReturnBtlCharacter`) | **no caller** anywhere (no `bl`, no PLT, no data pointer). Dead. |
| `ChrActionMagicUse` magic effect type **12** (does the same as `RecallHideEnemy`, `+0x7df8/+0x7df4` timers) and type 13 (`+0xbc |= 1`) | type = magic body byte 27 (`+0x34` of the loaded record, V: values 6, 10 match Libra and Jibaku). Shipped values: 0 (500), 3 (5), 4 (2), 1 (2), 6, 7, 10 (1 each). **12 and 13 are not used** by any of the 512 magics. Dead in data. |
| `ReflectionDamageOne` (a heal that lands on a battler with `+0xb4` bit 7 and HP > 0 calls `ReturnBtlCharacter`) | would need a heal/revive effect aimed at the hidden enemy; the target pickers skip KO'd enemies. I: not reachable for hidden rows in practice; no script was found that does it. |
| `ReturnEnemy` `0x39cbc0` | no caller. Dead. |
| Swap action 0x1d (`EneActionSwap`, bsc opcode `0x3c`) | zero occurrences in `bsc.dat` (TRIGGERS B22.x, re-checked with the walk: no `0x3c` reached in any category-0 or 1 block). Dead. |
| Script opcode `0x37` (set/clear mask bits in a battler flag word; kind 0 = `+0xb4`, mode 1 = clear) with mask `0x80` | only in block 51 (`m4` offsets 82 clear, 149 set), and there the current character is a **party guest** (search kind 1 id 8): see 3. No enemy block uses it. |
| Script opcodes `0xdc` / `0xdd` (set the sprite object's draw byte `+0x8e` to 1 / 0 for the current character, or a group) | **the one that works**: pure draw visibility; HP and the KO bit are unchanged. |

### 2.3 Chaos Elgo, s12 f13 (V, script walk; the trigger arithmetic is I until run)

Formation s12 f13: Chaos Elgo 578 at (20,4) visible; Barbara 579 and Freyr 627 at (-100,126), flag 1 (hidden). Barbara/Freyr blocks are empty (9 bytes, no script).

Chaos Elgo's block (4352 bytes) has `m0` (battle start, offset 1346), `m1` (offset 1513, the reaction/counter script) and `m4` (the turn AI, offset 8). In `m4`:

- Offset 165: `var3[0x20] += 1` (every pass that gets that far). `var3[i]` is the script variable array `BattleClass+0x87cc + 4*i` (V, `BSC_GetValue` kind 3), so `var3[0x20]` is at **`BattleClass+0x884c`**. `m0` sets it to 0 (offset 1418).
- Offsets 189..222: `IF flag2[0x20] is clear` and `var3[0x20] == 4` then `flag2[0x20] := 1` (opcode `07 02 0020 00`) and `GOTO 2023`. The flag array is `BattleClass+0x874c + idx` (bytes, V `BSC_SetFlag` case 2), so `flag2[0x20]` is **`BattleClass+0x876c`**. (The `IF type 0` sense: byte 5 of the operand = 1 means "true when the flag is clear", V from the case-9 code; the polarity of the `op07` last byte, 0 = set, 1 = clear, 2 = toggle, V.)
- The straight-line chain 2023 -> 2187 (loop) -> 2283 -> 2335 (loop over party members) -> 2431 -> 2625 has no other entry (the only jump into 2023 is offset 218, V by a branch-target scan of the walked script), so **the Barbara/Freyr entrance happens in the phase that Chaos Elgo plays on its 4th turn-script pass**: at 2656 `search enemy 579`, `opdd` (hide), `op50 mode 3` to **(340,140)** speed 1 (offset 2663), `search enemy 627`, `opdd`, `op50 mode 3` to **(350,200)** (offset 2677), then `op15` (animation) for both, then `opdc` (show) for both (offsets 2706, 2717), a cast of magic 388 through opcode `6e sub 3` (offset 2645; magic 388 has no name), messages `op0f` 0x235/0x236, and so on.
- The two are removed again near the end of the long `m4` script: offsets 4056..4077 search 627/579 and `op50 mode 3` to **(-50,105)**, speed 0.
- Nothing in this chain tests Chaos Elgo's HP or a party status; the gate is the pass counter `var3[0x20]` (it is also reset to 2 by other branches at offsets 322 and 368, so a long fight can re-use it; I: those branches are the "flag 0x26/0x27 scheduled phases"; not decoded).

**Direct test trigger (I, not run).** In a Chaos Elgo battle (s12 f13): write `var3[0x20] = 3` (`BattleClass+0x884c`, int) with `flag2[0x20] = 0` (`+0x876c`, byte), then let Chaos Elgo take its next action: the pass increments to 4 and enters the phase. Caveats: the flags `flag2[0x2a]`, `flag2[0x2b]` (`+0x877a`, `+0x877b`) must be clear (they are one-shot big casts that END the script before the increment, offsets 32 and 82), and the check at offset 137 (`var3[0x25] != param 0x15`) may END the script once to resync, so allow a second action. The alternative without any write is to play 4 of Chaos Elgo's actions (the counter increments once per `m4` pass, I). A `bsc.dat` byte patch is not needed.

### 2.4 The other hidden rows (V that no script names them; I for the consequence)

I walked every reachable `op0b` (search character) with kind 2 (enemy by id) in all 2050 blocks. Hidden-row enemy ids named by a script: 58 (Hatch, block 57), 559 (block 557 `m0` and block 559 itself), 565..568 (block 564), 641 (block 576), 579/627 (block 578). **Not named by any script:** 153 (s3 f187), 156 (s4 f43), 209 (s4 f185), 449 (s9 f181), 515 Gehenna (s11 f15), 586 (s12 f20). For those the hidden row can never become visible through a script search; with the paths in 2.2 dead in data, I conclude they are never shown in normal play (their formation entries are probably used by a different mechanism in the original, or unused). In particular **Gehenna (s11 f15)**: Empyreo (514) has an `m1` reaction script that, when its HP (param 5) is 0, plays a death sequence and **changes its own model** with opcode `0x35` (model word 0x82 = 130 = Gehenna's model, V from the monster record) and runs the transform action 0x15; Gehenna's own block only has an `m3` script of shakes and messages. So s11 f15 looks like "Empyreo transforms into Gehenna's picture" and the hidden Gehenna row is a spare slot (I: not run; whether the fight continues against Empyreo's body after the transform, or ends there, is a runtime question for M: R3).
Group formations (153, 156, 209, 449, 586 style, many hidden copies next to one visible enemy) look like spare slots for a "reinforcement" feature that no data uses (I).

For the shift in B37 this means: **hidden rows should be left in `L_form` as B37 did not include them when a visible row exists; a hidden row that a script reveals (579, 627, 641, 565..568, 58, 559) is positioned by absolute script moves, which the B37 hooks cover.**

## 3. The 14 absolute-move candidates (V by an opcode walk, replaces the byte scan of B37 3a)

Walk of every reachable instruction of every enemy block (`m0`, `m1`, `m2`, `m3`, `m4`); a move acts on the "current character" set by the preceding `op0b` (search kind: 0 = the script's owner, 1 = party member by id, 2 = enemy by id, 3 = target list).

| Block (enemy id) | script @offset | Op and position | Who moves (V) | Verdict for the enemy shift |
|---|---|---|---|---|
| 51 Baugauven (s0 f155 only) | m4 @52, @59 | 0x50 mode 3 and 0x53 mode 2, (360,150) | **party member id 8** (`0b 01 0000 08` at 47) | party-side coordinate (360 is left of the party home x 400..472), **no hook** |
| 80 Drake (s1/s2 f50, f64) | m4 @84 (512,512), @98 | 0x53 mode 2, (512,512) then (320,162) | party member id 9 (`0b 01 0000 09`) | party side, no hook |
| 101 Ceres (s1/s2 f93) | m4 and m0 @65 | 0x50 mode 3, (360,150) | party id 9 | party side, no hook |
| 506 Cocytus (s10 f176) | m4, m0 @533 | 0x50 mode 3, (360,150), speed 1 | party id 18 | party side, no hook |
| 576 Elgo (s12 f11) | m4 @410 | 0x50 mode 3, (-200,60), speed 0 | the owner (search kind 0) | **enemy**: sends itself off-screen left (to swap with its hidden twin 641); with a shift it should stay off-screen: hook adds the (negative) offset, harmless |
| 578 Chaos Elgo (s12 f13) | m4 @2663 | 0x50 mode 3, (340,140), speed 1 | **Barbara 579** | **enemy**: hook needed (lands 340 + offset) |
| 578 | m4 @2677 | (350,200), speed 1 | **Freyr 627** | enemy: hook needed |
| 578 | m4 @4065, @4077 | (-50,105), speed 0 | 627 and 579 | enemy: leave to the left (hook adds the offset, still off-screen) |
| 633..637 Gigantuar (s15 f11..f15) | m0 @478 | 0x50 mode 3, (160,140) or (190,150), speed 15 | the owner | enemy: formation row x = -60; B37 section 5 sets s = 0 for these formations, so the hook must add the same 0 (or use the per-formation offset) |

That is 18 instruction hits (B37 counted 14 by a byte scan; the walk finds the 0x53 pair at 80 @84 (512,512), the 576 move and the second Chaos Elgo pair). **Only Chaos Elgo (578), Elgo (576) and Gigantuar (633..637) are enemy moves.** The hooks of B37 (`0x38c790`, `0x38e518`) act on `BTLACT+0x14 == 1` (enemy battlers) only, so the party-guest moves of 51/80/101/506 are correctly left alone (V: the search kind 1 target has `+0x14 == 0`).

### How M can see them run

- **Chaos Elgo (id 578), s12 f13**: see 2.3. Its `m4` must reach the phase at offset 2023 (var3[0x20] = 4). The visible result is Barbara and Freyr appearing at the right side of the field (x 340 and 350, so at 4:3 they sit near the party's side), then leaving to x = -50 near the end of the script.
- **Baugauven (51)**: formation s0 f155 only (a tutorial-like fight, I); the script (`m4`, entered at offset 11 when the dispatcher at 167..279 reaches the 5th step, i.e. the variable test `param[0] == 5`) makes the **guest party member 8** step to (360,150), shows it (clears bit 0x80 of its `+0xb4`, offset 82) and later hides it (sets it, offset 149). It is a party-guest entrance, so it does not exercise the enemy hook.
- **Gigantuar (633)**: s15 f11 (also f12..f15); `m0` runs in `InitBtl` step 4 and moves it from x = -60 to (160,140) at speed 15: it exercises the `0x38e518` hook at battle start without any trigger.
- **Elgo (576)**: s12 f11; `m4` @410 moves it off-screen to (-200,60) (the phase swap with the hidden second Elgo, 641).

## 4. Claims not verified (I), split by who checks

### Static (orchestrator)

1. S1. The exact condition for the Chaos Elgo `m4` pass counter: that `var3[0x20]` is incremented exactly once per AI decision and that no earlier `ENDff` (offsets 32, 82, 152 or 164, flags 0x2a/0x2b and the `var3[0x25] != param[0x15]` check, with `param[0x15]` = which field?) eats the first passes. Read the `BSC_GetParamValue` jump table entry for index 0x15 and the `m0` init (`var3[0x25] = param[0x15]` at 1430).
2. S2. Polarity of `IF type 0` (operand byte 5 = invert) and `op07` last byte, taken from the case 9 / case 7 code; a Capstone check of the two tests would remove the doubt.
3. S3. Whether any `m0` / formation init script sets bit 2 of `+0x7de8` after the roll (opcode `07 05 ...` with a value 4): a full scan of all `m0` blocks and the formation scripts for `op07` kind 5 (I only looked at 578's `m0`).
4. S4. What `BTLACT+0xa4` (the `S` skip-roll term) is, and the member fields `+0x158` / `+0x15c` (surprise / back-attack prevention passives, I from names only): decode from `SetJobStatus` / passive bodies.
5. S5. Empyreo's `m1` and what happens to the fight after the `0x35` transform at offset 387 (does `CheckBattleEnd` end the battle because Empyreo's `+0xb4` is set; what is param 5 = HP at 451; is Gehenna 515's `m3` ever started). This decides whether s11 f15's hidden row matters at all.
6. S6. Which battle scripts read `0x7dec` bits (set by `ReturnBtlCharacter`, `0x4000`) and what `BSC_GetOtherValue` `0x69` (= `+0x7e00`, visible enemy count) feeds, to see whether any boss waits for "all enemies gone".
7. S7. The monster-record field behind `BTLACT+0xa4`, if it is the "no preemptive/back attack" boss marker, would explain why boss formations never mirror.

### Runtime (M)

1. R1. After `InitBtlStatus` returns (hook at `0x383fe8`), log `+0x7de8` for a normal battle and for `--force-back`: bit 2 set and the formation unmirrored x of an enemy before and after your offset. Also log whether a battle ever has `+0x7de8 & 7` set without `--force-back` (random roll).
2. R2. Chaos Elgo s12 f13: write `var3[0x20] = 3` (`BattleClass+0x884c`) and `flag2[0x20] = 0` (`+0x876c`) before its first action; check that Barbara/Freyr show at (340,140) and (350,200) (with the hook: those minus the offset) and leave at (-50,105) later. If nothing happens, log `var3[0x20]` after each Chaos Elgo action to learn the real increment.
3. R3. s11 f15 (Empyreo / Gehenna): what is shown after Empyreo's HP reaches 0 (transform, battle ends, or Gehenna visible).
4. R4. Hidden rows with no script (s3 f187, s4 f43, s4 f185, s9 f181, s12 f20): confirm they never appear and the battle ends when the visible enemies are dead; if one does appear, log which function ran `ReturnBtlCharacter` (breakpoint `0x39c23c`).
5. R5. Gigantuar (s15 f11..f15): with the `0x38e518` hook and s = 0 the run-in must end exactly at (160,140) / (190,150); with a non-zero offset it must end at the shifted place.
6. R6. Back attack with the new hook: enemy base x unchanged, hit rects and hand at the mirrored places, Barbara/Freyr scripted moves in a back attack (Chaos Elgo is a boss fight and probably never rolls it: I, because of `S`).

> Orchestrator check 12-09 (Capstone): InitBtl calls the SetBtlEnemyParam PLT stub at 0x383fc4 and the InitBtlStatus PLT stub at 0x383fe4, in that order (**V**).
