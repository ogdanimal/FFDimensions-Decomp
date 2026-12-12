# Optional game bug fixes: a time-boxed check (worker M, 12-12)

Read in the 1.2.0 Ghidra decompile (`analysis/decomp/libjniproxy.c`, line numbers below). V = read in code; P = plausible or inferred.
Not checked yet in 1.1.3. The same functions exist there (rewards113.c twins), so a fix needs the 1.1.3 addresses too.
No code is changed. The owner picks which fixes go in, each as an option that is off by default.

## 1. RES / Spirit: both are used (no bug)
- **Stat → BTLACT** (`SetMemberStatus`, line 75750, copies the member record GameClass+0x1a180 + idx*0x4c4):
  - +0x3c STR, +0x40 VIT, +0x44 INT, +0x48 Spirit, +0x68 AGI.
  - +0x4c ATK, +0x54 hit, +0x58 DEF, +0x5c evade, +0x60 magic defence, +0x64 magic evade.
  - INT and Spirit V: `ResetIntBurst` / `ResetMindBurst` clear their bursts. The STR / VIT / AGI names are P.
- **Spirit (V):**
  - It is the attacker power of magic whose record +0x28 = 2 (INT for 1). That covers `CalcNormalMagicAttackDmg` (84003), `CalcMagicDmg` (84596) and
    `CalcMagicDmgPer` (84104); heals use the same path.
  - It scales the magic hit chance in `IsMagicHit` (84451).
  - For a party defender it cuts magic damage by (0x200 − (INT + Spirit)) / 0x200 (84055-84058, 84650).
- **"RES"** is not a number in the code. The menu label comes from data (`GetUserMemberString`). The two resistance-like numbers are
  both read:
  - Magic defence +0x60 cuts magic damage by (255 − mdef)/255 (84042-84047). It is set to 0 under status 0x20.
  - Magic evade +0x64 is read by `IsMagicHit` (84454).
  - Element resistance (+0x70..+0x7c, `CalcElementPoint`) and status immunity (+0x94/+0x98) are bit masks.
  - **No stat affects status-hit chance**: `CalcAddStatus` / `CalcMagicStatus` roll the move's own chance against the immunity bits only (V).
  - So if the FAQ's "RES" means status resistance, it has no numeric effect by design. If it means magic defence, it works.
- **Verdict:** no bug. Optional (not proposed): none.

## 2. Sleep / Confusion: damaging physical hits wake, spells don't (no bug; corrected 12-12 by runtime tests)
- **The wake** is in `BattleClass::SetNormalPhysicAttack` 0x39f1fc, line 83838 (1.1.3: 0x9445a, the same test at its -4 offsets):
  - If the target took damage (+0xbc bit 4) and has +0xb4 bit 0x400 or 0x800, then +0xd8 |= 0xc00.
  - `ReflectionDamageOne` 0x3a2904 moves +0xd8 to +0xdc (86533) and calls `ClsStatus` 0x3a2e54, which clears those bits. For 0x800 it also cancels the queued command and zeroes +0x230.
  - That is the only `+0xd8 |= 0xc00` in the binary (V, grep).
- **Physical abilities use the same function (V, runtime, desktop 1.2.0, 12-12).** Precise Shot (147, Ranger), Aurablast (111, Monk), Saber Dance
  (136, Dancer) and Darkness (95, Dark Knight) were all recorded by `SetNormalPhysicAttack` (hook log: attacker magic id +0x46c set). With Sleep
  (0x800) poked on the Manatortoise, Precise Shot did 93 damage and woke it with no fix. Aurablast / Darkness missed (0 damage) and did not wake:
  as with Attack, only a damaging hit wakes.
- **The no-wake path** is `SetNormalMagicAttack` 0x39fd44 / `SetMagicDamage` 0x3a1314: spells, items and summons (and Vacuum Wave, whose
  "halve HP" does not count as a hit). That is the game's design (magic does not wake), not a bug.
- The first version of this note (static reading only) said abilities went through `SetNormalMagicAttack` and called it a likely bug; the runtime
  test above disproved it, and the owner dropped the planned optional fix (12-12).
- **Bits (P, runtime):** a desktop `--bpoke` of +0xb4 on an enemy (scratch bug/st.png):
  - 0x400: the enemy hit itself, so this is **Confusion**.
  - 0x800: the enemy stayed idle, so this is **Sleep** (its ClsStatus branch also cancels the queued command).

## 3. Unused or empty effect handlers (no player-facing bug found)
- **`ChrActionMagicUse` 0x3a6a34 (89664)**, switch on the magic body's +0x34:
  - Type 11 only plays action 0x21 (no target, no damage).
  - Types 12 and 13 are hidden-enemy recall / target flags.
  - None of the 512 magic records uses 11, 12 or 13 (V, data walk in DATAFILES.md / BATTLE-B38.md 2.2).
  - `RecallHideEnemy` 0x3a1f04 and `ReturnEnemy` 0x39cbc0 have no caller.
  - So this is dead code, not a bug: no data reaches it.
- **`SetMagicDamage` 0x3a1314:**
  - Damage kind +0x22 handles 1-5.
  - The +0x34 cap kind handles 1-4.
  - Status mode +0x3e handles 1-3.
  - Other values do nothing. Whether shipped data uses others is unknown (P: probably not, like 11-13).
- **`SetMagicStatus` 0x3a32c4:** every id 0..0x11 has a body. Ids above 0x11 do nothing.
- **Slow petrify bit 0x100:** a cure DOES stop it (V, runtime 12-12, desktop 1.2.0): Aigis poked with +0xb4 = 0x100 and counter +0x1f8 = 1
  (`--bpoke`, formation 1); Golden Needle and Remedy each cleared +0xb4 to 0 (`--bpeek`), and with the bit gone `AddSlowlyStone` restarts the
  counter at 0 on any new slow petrify. No bug.

## 4. Card (Matching) minigame: no bug (event script, not native code; read through 12-12)
- Scenario 7, map 350, event 1 (`evdump.py 7 350`, 490 lines):
  - The pair check compares the two looked-up values correctly (line 102), and picking the same card twice is refused (45).
  - The reward table (5..100 per pair count) is given once (214-229).
  - Input is only polled at line 37, so taps during the flip are ignored.
- **The two oddities, read through (12-12, `evdump.py 7 350`; no bug):**
  - 7th pair: lines 242-243 skip the effects of cards 12 (+1 try, 323), 27 (reveal, flag2[1], 344), 118 (reshuffle / penalty, 363) and the
    17-20 set counter (+1 try at four, 272). With 7 pairs found only two cards are left, and the next pick always matches, so none of
    those effects could change anything; the game is won at the 8th pair (197). Card 7's Gil bonus runs before the jump (240-241, 452), and
    the collection flags flag2[20..27] are set when the pair matches (103-118), so no special pair loses its flag.
  - Try counter: 132 is the miss penalty; 193 is a one-shot penalty armed by card 118's bad outcome (flag2[2], message 02fe, 1 in 3,
    line 368-370) and skipped while the reveal (flag2[1]) is active. Intended, not a double count.
- **Optional fix:** none needed.

## Summary for the owner
| # | Finding | Bug? | Optional fix | Risk |
|---|---|---|---|---|
| 1 | RES / Spirit are read (magic power, magic hit, magic damage cut). No stat changes status-hit chance | no | none | - |
| 2 | Damaging Attack and physical abilities wake Sleep / clear Confusion; spells, items and summons don't | no (design; V by runtime test) | none (owner dropped it 12-12) | - |
| 3 | Magic types 11-13, RecallHideEnemy and ReturnEnemy are unreachable | no (dead code) | none | - |
| 3b | Slow petrify (0x100) and a Stona-type cure | no: Golden Needle and Remedy clear it (V, runtime) | none | - |
| 4 | Card game: a special pair found last skips its effect | no: one pair is left, its effect cannot matter; flags are set at the match | none | - |
