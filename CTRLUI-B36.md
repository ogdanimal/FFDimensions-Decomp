# CTRLUI-B36: why the card game ignores the pad d-pad, who else polls keys (worker B, 12-08)

Request B36 / Q69 (a)-(c). V = verified in the decompile, the event data (docs/decomp/evdump.py over every scenario's maps)
or a Capstone disassembly; I = inferred. Addresses are image offsets (Ghidra address minus 0x100000). FieldClass =
GameClass + 0x350d0 (as padui.c `sel_field`), GameClass = `*g_myApplet`. Scratch: /tmp/claude-1000/s/797398787281/scratchpad/b36/.

## 0. Short answer

- **Root cause (V).** The d-pad key bits on the field are written by `MoveMainProcess` (0x3b43c4) from the slide-pad
  `CalcDir` answer (so keys.c's override feeds them), but only inside a guard that is false during the card game. The guard:
  no blocking event is running (`CheckSyncEventActive` 0x3d051c, see 1.2), field mode is stable, and `FieldClass+0xe46c < 1`.
  Event 1 of scenario 7 map 350 is a `range_in_always` event, so it runs as a **blocking** event for the whole game, and the
  map's parallel event 28 keeps `+0xe46c` at 30. Both make the guard false, so no d-pad bits are ever written, and
  `etc(0,4,0)` reads 0. A works because padui writes 0x100020 itself (held + trigger).
- **Flag (a).** `FieldClass+0xe46c` (GameClass+0x4353c) > 0 is the only flag of the kind you asked for; details in section 1.
- **Recommendation (section 4).** Write the four d-pad bits as **held-only** App+0x2c bits (no trigger), one direction at
  a time, gated on `+0xe46c > 0` (a few maps) or on scenario 7 map 350 as the fallback. Unconditional writing is also safe
  for the field and menus, but changes one other behaviour (op 0x67 key waits, 3.3), so gating costs nothing and I prefer it.

## 1. (a) The flags

### 1.1 Script variable block 5 = player-control locks (V)

`MoveScript` (0x3d292c) VARIABLE writes of type 5 land in FieldClass ints; `GetVariable` 0x3cc3bc / `SetVariable` 0x3cc524 /
`SetReferenceVariable` 0x3cd798 agree. In scripts they appear as `var5[i]`:

| script var | field | writer | meaning |
|---|---|---|---|
| `var5[5]` | `FieldClass+0xe468` (GameClass+0x43538) | scripts only (V: no other writer in the decompile); `MoveMainProcess` decrements it by 1 per tick | **player control lock**, ticks. `MoveCharaControl` (0x3b780c) returns before reading any walk input while it is > 0 (the controlled chara does not walk, the slide pad's `+0xa2/+0xa4` bytes are cleared). Scripts set it to 2 (a two-tick lock refreshed by a range event) or 30/120 |
| `var5[7]` | `FieldClass+0xe46c` (GameClass+0x4353c) | scripts only; decremented by 1 per tick in `MoveMainProcess` | **field UI suspended**, ticks. While > 0: the on-screen menu/save buttons and slide pad are not drawn (`DrawMainProcess` 0x3b5124 skips `MenuWidget::Draw`), `MoveMainProcess` skips its whole key/touch-to-bits block (the one that writes the d-pad bits), and `MoveCharaControl` also clears the pad bytes. Taken together: "a script owns the screen" |

Both are refreshed by script, not by the engine: map 350 event 28 (parallel, no appear conditions, so it re-runs every time it
ends) does `var5[5] = 30; var5[7] = 30` each pass. So during the card game both are 30 down to 1, never 0 (V from the dump).

Maps whose scripts set `var5[7]` (V, evdump `--find`, map 10000 excluded: it has none): scn7 maps 350 (ev28, 30), 9901 (ev55, 30),
9999 (ev18, 30); scn14 maps 1405, 1452, 7777 (ev1 = 5, ev3 = 120). `var5[5]` alone (= 2, a 2-tick control lock, UI not hidden): scn4 map 908
ev4; scn11 maps 2501, 2503, 2504 (many events). Nothing else.

### 1.2 `CheckSyncEventActive` (0x3d051c) (V)

Despite the name it returns 1 while any event's top stack frame is live with sync flag 0, i.e. while a **non-parallel** (blocking:
auto, call, select, hit, range_in_*) event is running; parallel events do not count (EVENTS.md: sync = boot == parallel). Effects
while it is 1: `MoveCharaControl` does not walk, and the `MoveMainProcess` bit-writing block is skipped (same guard as above).
It is true during every dialogue/cutscene, so it is too broad to be "the minigame flag" alone, but it is the reason the d-pad
bits vanish in any long-running range event.

### 1.3 Other candidates checked (V, none better)

- No map-header flag is involved: the map flag word (`FieldClass+0xdc28`, MAP_FLAGS 0x64) only has 0x2000 (events disabled) as a
  documented bit; nothing in the key paths reads it.
- Field mode word `+0xc18/+0xc20` (mode changes: menu/battle/shop): the guard requires them unchanged; the minigame stays in field mode.
- `IsScriptButtonSelectPushEnable` / script buttons (`+0xfbd8` widget +0x40/+0x44) are the on-screen script buttons (etc idx 5); unrelated.
- A key-wait is the other signal: op 0x67 (KEY_INPUT) arms a wait that `UpdateWait` (0x3c22c4) polls every tick through
  `SetTriggerKeyPush` (0x3c26d0, only caller). A hook there would mean "a script is waiting on keys right now" (I: usable by M, covers
  all 100+ op 0x67 sites, not only the minigame).

## 2. Why A works and the d-pad does not (V)

Map 350 event 1 begins `op67 0200001f` (wait for any script key in mask 0x1f) and then reads `etc(0,4,0)` (held word): each of
the lines `== 1 / 2 / 4 / 8` is an exact compare (up/down/left/right, one direction only), then it starts a CHARA_ACTION on chara 0x7d, waits
for it (op 0x69) and ends; the range event restarts and waits again. So one move is one event cycle. The wake-up and the compare see the same
held word in the same tick (the wait is satisfied inside `SetTriggerKeyPush`, which reads `KeyState`, then the script runs on).
Without any d-pad bit the wait never completes. A completes it because 0x100020 contains script bit 0x10, and line 37 reads trigger 16.

Capstone check of `MoveCharaControl`: it calls `CalcDir`, and takes the slide-pad path only when the direction is nonzero **and** the
magnitude (out parameter) is at least the zone threshold (0.075 or 0.15, the `fcsel`/`fcmp s0, s9` at 0x3b7a68); otherwise it falls back to
`KeyState(0xf0000)` with priority up, down, left, right (4 directions). So the key path is only the fallback when the pad is idle (V).

## 3. (b) Readers of the d-pad bits while on the field

All V from `GameClass::KeyState/KeyTrigger/KeyRepeat` callers (the word is `GameClass+0x17544` held, `+0x17548` trigger, `+0x1754c`
repeat; SetKeyData as in GAMEPAD.md).

### 3.1 Held (`KeyState`) readers

| Reader | Address | What it does with d-pad held |
|---|---|---|
| `MoveCharaControl` | 0x3b780c | walking fallback `KeyState(0xf0000)` (see section 2). Guarded by `+0xe468 <= 0`, no blocking event, mode stable, `+0xfbd0 > 0xf`, touch flag `+7` clear |
| `GetPassFlagsOfControl` | 0x3b80f8 | rebuilds the move direction from 0x20004/0x80100/0x10010/0x40040 for pass tests; only called by `SetMoveCharaControlParam` (0x3b8028), i.e. part of walking |
| `KeyStateToMoveFlag` | 0x3b94f8 | same four-mask direction code; no direct `bl` found in the decompile text (I: dead or via a pointer) |
| `MoveMainProcess` | 0x3b43c4 | does not read the d-pad itself: it **writes** `App+0x2c |= dir` (and a first-press trigger `App+0x30` when touch is down) from `CalcDir`/`CalcSubDir`; reads `KeyState` of the bits it is about to write, to avoid a duplicate trigger |
| `GetReferenceEtc` type 4 | 0x3cf0d8 | the scripts' `etc(0,4,i)`: idx 0 held, 1 trigger, 2 repeat over the 8-entry table |
| `SetTriggerKeyPush` | 0x3c26d0 | per key-wait tick: held bits -> script bits, posts a trigger-2 record; also `AddKeyState(script bits)` (adds the small script values 1,2,4,8,0x10... to the held word for the rest of the tick; I: harmless, but it means held word values seen by scripts after a key wait are not exactly what the host wrote) |

### 3.2 Trigger readers (only matter if the host also writes the d-pad as a TRIGGER)

| Reader | Address | d-pad effect |
|---|---|---|
| `MoveMessage` | 0x3c4c3c | `KeyTrigger(0x1f03fe)` = any d-pad/OK/digit: advances a message page |
| `MoveSentence` | 0x3c6b44 | same mask, advances/skips a sentence |
| `MoveMainProcess`, `MoveMapName` | 0x3b43c4, 0x3b56c4 | `KeyTrigger(0xdf0174)` (d-pad, OK, soft2, digits 2/4/5/6/8): skips the map-name banner |
| `MovePlayer` | 0x3b4eb8 | only 0x100020 (select event), 0x200000, 0x400000 (menu): **no d-pad** |
| `CheckRangeEvent` | 0x3b528c | only 0x100020 |
| `GetReferenceEtc` idx 1/2 | 0x3cf0d8 | scripts polling trigger/repeat (3.3: scn14, scn11, scn4, scn7 9901) |

### 3.3 Menus, battle, shops (V)

Every `MenuClass` function (MenuFunc 0x3fa684 ... ShopItemNum 0x407bcc) and every `BattleClass` function (BattleScene 0x383b08,
IsBtlWait 0x384850, BattleMenuExec 0x3861d8, SelectTargetExec 0x393434, BattleMenu* 0x3949d8-0x3954bc, GetCursorMove 0x3959a4) reads only
`KeyTrigger` / `KeyRepeat`, never `KeyState`. Repeat is derived from trigger words in SetKeyData (GAMEPAD.md section 1), so a **held-only**
d-pad bit cannot move any menu or battle cursor. Menus are not open during the field walk anyway (field mode changes first).

### 3.4 Would writing the bits on the field everywhere cause side effects?

- **Held-only, all the time, one direction at a time (V reasoning + I runtime):**
  - Double movement: no. When keys.c's override is active it answers `CalcDir` with magnitude >= the zone threshold, so the slide path
    runs and the key fallback is never reached; `MoveMainProcess` already ORs the same bit into App+0x2c, so the host bit is idempotent
    there. In the stick's turn-only zone the fallback may run (already true today via `MoveMainProcess`).
  - Menu cursor movement: no (3.3).
  - Message skip: no (triggers only).
  - **One real difference:** an op 0x67 key wait (100+ sites: 0x1f/0x3f/0xff/0x31f masks, i.e. includes script bits 1-8) is satisfied by a
    held d-pad bit, so a player holding a direction when a "press a key" beat appears skips it (on touch Android only OK did). Cosmetic. In
    scenario 7 map 9901 (slots, polls trigger 16 after the wait) a d-pad press loops back to the wait (V: `goto 60` is past the end, EXIT).
- **As a TRIGGER (do not):** advances messages/sentences and the map-name banner (3.2). Walking users would skip text by moving.
- Diagonals: scripts compare the word with `==`, so two held directions (e.g. 0x60000) match nothing in map 350 and the 725/908 style polls.
  Write one bit (dominant axis) while the minigame runs.

## 4. (c) Every script that polls keys (V, evdump `--find 'etc(0,4,'` over all 14 scenario packs)

`etc(0,4,i)` indexes: 0 held, 1 trigger, 2 repeat (never used), 3 = save-scene result, 4 = `GetSceneEffectActive`, 5 = script-button id
(0xffffffff or 0xffff-masked, `FieldClass+0xfbd8`). Only idx 0/1 are key polls. Map 10000 is the common-event map copied into every pack
(events 265-280 appear identically in all 14 scenarios); it has no `var5` locks.

| Where | Poll | Needs the d-pad? | Lock state while polling | Works on pad today? |
|---|---|---|---|---|
| **scn7 map 350** ev1 (card game) | held `==1/2/4/8` after op67 wait; trigger 16 | **yes** | blocking event + `+0xe468/+0xe46c` = 30 | **no** (guard false, section 0), A works |
| scn9 map 725 ev3 (range, flag-gated) | held `==1/2/4/8` with a per-direction flag | yes | blocking range event, no var5 lock | I: yes (bits written the tick before the event starts) |
| scn8 map 1907 ev11/ev12, scn9 map 1103 ev32 (range) | held `==2` (down), plays SE + a chara action | yes (down) | none | I: yes, same reason |
| scn4 map 908 ev4; scn11 maps 2501 ev5, 2503 ev4, 2504 ev4 (range) | `var2[0] = etc(0,4,0)`, then bit tests 1/2/4/8, chara 0x7d move (op68 0x10-0x13) | yes (4 dirs) | `var5[5] = 2` only (UI not hidden, `+0xe46c` = 0), blocking event | I: yes (these are the one-step sliding floors; a 2-tick lock refreshed per pass) |
| Common events scn* map 10000 ev267 (lines 226, 251), ev268 (line 224) | `etc(0,4,0) == var2[x]` over 1,2,4,8 with tile attribute checks | yes (held direction vs facing/tile, shared by every map's walking-assist/slide code) | none | I: yes, normal field |
| map 10000 ev267 lines 32/240/262, ev280 | `etc(0,4,4/5)` | no (scene-effect flag, script button) | | n/a |
| scn14 maps 1405, 1452, 7777 ev3 (parallel, after ev1 sets `var5[5/7]` = 5 then 120) | trigger `==16 / 1 / 2 / 4 / 8`: any single key skips to the fade | any key | `+0xe46c` = 120 | A already skips (OK trigger = 16); d-pad optional |
| scn7 map 9901 ev2 (slots); scn11 map 1 ev11; scn4 map 2 ev21 | trigger `==16` (OK) | no, OK only | 9901: `+0xe46c` = 30 | yes (A) |
| scn0 map 9999 ev42 | trigger `== 0` (nothing pressed yet) | no | | yes |
| op 0x67 key waits (about 110 sites in every scenario, masks 0x1f/0x3f/0xff/0x31f/0x31f) | wait via `SetTriggerKeyPush` | any key | varies | A completes them; the d-pad only matters where a script then reads idx 0 (map 350 only) |

Net: map 350 is the only place where the d-pad is needed AND the existing writer is blocked. Every other held-direction poll runs with
`+0xe46c == 0` and a short blocking event, where `MoveMainProcess` has written the bits on the previous tick (I: same code path as touch).

## 5. Recommendation

1. **Do not write the d-pad as a trigger on the field** (message/banner skips, 3.2).
2. **Gate = `FieldClass+0xe46c > 0`** (read `rd32(game + 0x350d0 + 0xe46c)` in the padui field branch, once per tick, same place that writes
   0x100020 for A). When true and a d-pad button/stick direction is down, OR that direction's bit (0x10000 left / 0x20000 up / 0x40000 right /
   0x80000 down; the four masks contain these, V) into `App+0x2c` every tick it is held (held-only, one direction, dominant axis for the
   stick). Leave the keys.c walk override and the existing `MoveMainProcess` path untouched.
   - Why not unconditional: it works (3.4) but adds the key-wait skipping on ordinary maps and risks the hypothetical `==` polls
     seeing diagonals; with the gate it only touches the maps in section 1.1 (350, 9901, 9999, scn14 maps 1405, 1452, 7777), where extra d-pad
     presses are harmless (9901/9999/scn14: any key already acts; 9901 loops back to its wait).
   - Why not scenario + map: it is the same result today, but breaks if another map ever sets `var5[7]`; the flag is the game's own signal.
     Use "scenario 7 (`GameClass+0x19fe0`) and map 350 (`FieldClass+0xdc10`)" only if M finds the `+0xe46c` read unreliable.
   - Optional narrower gate: also require "a blocking event is running" (hook `CheckSyncEventActive` or read the event stacks); not needed.
3. Keep A as is (0x100020 held + trigger). Do not combine it with a d-pad bit in the same tick in the minigame (`==` compares).

## 6. Open claims

### Static (orchestrator can check from the binary/docs)

- S1. `KeyStateToMoveFlag` (0x3b94f8) and `SetTriggerKeyTrigger` (0x3c2d74) have no direct caller in the decompile text; scan for
  vtable/data references and `adrp`+`add` before treating them as dead (does not change the recommendation).
- S2. That nothing besides `MoveScript`/`SetVariable`/`SetReferenceVariable` writes `FieldClass+0xe468/+0xe46c` (the decompile shows
  only those; a raw-offset sweep with Capstone `str ... #0xe46c` would close it).
- S3. The `AddKeyState(script bits)` side effect in `SetTriggerKeyPush` (3.1): whether the table values really are 1/2/4/8/0x10... added to the
  held word (B33 read the table as script bits; confirm with a Capstone read of 0x318ab8).
- S4. The scn4/8/9/11 held polls (rows marked I in section 4) are short blocking range events; confirm none sets `var5[7]` through a
  CALLed common event (the `--find` ran per map and covers inline writes only; common events 265-280 contain none).

### Runtime (M)

- R1. Card game on a pad with the gate in place: one d-pad press moves the hand exactly one card, holding repeats at the chara action
  rate, A flips; the player chara does not also walk (expected: no, `MoveCharaControl` is blocked).
- R2. Log `FieldClass+0xe468` / `+0xe46c` during map 350 (expected 30 counting down and refreshed each tick), and 0 on ordinary maps
  (so the gate is off there).
- R3. The held-direction maps (scn9 725, scn8 1907, scn9 1103, the sliding floors scn4 908 / scn11 2501-2504) already react to a pad d-pad
  without any change (expected, I). If one does not, the same gate would not fix it (their `+0xe46c` is 0); report which.
- R4. Slots (scn7 map 9901) and the scn14 maps 1405, 1452, 7777: d-pad does no harm with the gate (expected loops/skips only).
- R5. A held direction while a "press a key" beat appears elsewhere does not matter because the gate is off there (R2 covers it).

> Orchestrator check 12-09 (Capstone/raw scan): `KeyStateToMoveFlag` 0x3b94f8 has no direct b/bl and no adrp+add address load; its one u64 occurrence is the .dynsym export (PLT callers not separately mapped). Consistent with "no caller" (V for direct/address refs).
