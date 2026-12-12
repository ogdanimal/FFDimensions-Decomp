# Field event scripts (B15)

Written 2026-12-07 by worker B. Addresses are image offsets (Ghidra address minus 0x100000); `FieldClass+X` are byte
offsets in the object (`GameClass+0x350d0`, see STATE.md). **V** = verified in code, **I** = inferred.
Static reading only: nothing here has been run, and the actual script data of the first map was not decoded.

## Summary for A

- Each field map (and one extra "common event" file) carries a list of **events**. An event has a 0x3f-byte header and a
  list of **script lines**; a line is a length-prefixed byte string whose first byte is the **opcode** (0..0xab).
- Every logic tick `MoveMainProcess` (`0x3b43c4`) calls `MoveEvent` (`0x3d2344`) for every event. That runs a small
  per-event state machine that executes **one opcode at a time** (`MoveScript`, `0x3d292c`) and keeps going in the same
  tick until something has to wait or the script ends.
- Waiting (text window, fade, key, frame counter, menu, battle ...) is done with a **wait record** per event that is
  satisfied by **triggers** (a 32-entry queue of `(type, value)` pairs that game systems add to).
- **Nothing in the interpreter calls Java directly.** The only Java calls are reached through other systems the
  opcodes start: name entry (`getEditText`/`createEditText`, below), message text (`drawFont`), sound, saving.
- **Name entry needs a real string back from `getEditText`** (see "Name entry"): a null result leaves the name empty and
  the OK button refuses an empty name, so the opening cannot continue.
- Opcodes 0x56 (COMMENT), 0x65 (IF_END), 0x6a (LABEL) are in the jump table's "invalid" bucket together with all unused
  opcodes: they only write a debug string and return, so they act as no-ops (V, jump table checked).

## Data layout (V unless marked)

Map file blob (read by `GameClass::ReadBuffPackAndHeaderMap`, `0x3f2864`, which finds `mapId` in the header table loaded from
`mpkh<scenario>.dat` and copies the slice out of `mpk<scenario>_<n>.dat`; see MAPDATA topic, not written yet):

```
u32 BE  infoSize              map info block is blob[4 .. 4+infoSize)   (LoadMapInfo 0x3bb03c)
u8      eventCount            blob[infoSize+4]
event[eventCount]             starting at blob[infoSize+5]
```

`FieldClass::LoadMap` (`0x3b1bd4`) builds the tables, in this order: map events first, then the **common events**
(`LoadCommonEvent`, `0x3af2c0`) appended after them. Common events use the same blob layout; the blob is the "map" whose id is
the word at offset `0x8d` of the field constant block (`field_constant.dat`, pointer at `FieldClass+0xfbc0`). An event index
`>= FieldClass+0xf3d8` (map event count) is a common event. Total = `GetTotalEventCount` (`0x3d1190`).

### Event record (as stored, V)

| Offset | Meaning |
|---|---|
| 0 (word, big-endian) | event id (what scripts and the game call the event; `GetEventID`) |
| 2, 3 | x, y cell (range events: top-left) |
| 4, 5 | width, height in cells (range events) |
| 7 | type; **0 = character (NPC/object) event**, others have no sprite (`InitEventData` only builds a character for 0) |
| 8 | boot condition, see below |
| 9 .. 0x27 | six "appear" condition slots (see "Appear conditions") |
| 0x28 .. 0x3e | character parameters (image word at 0x2b, layer byte at 0x2e, speed/anim bytes, offsets at 0x39/0x3a). Only the fields `InitEventDataOfChara` (`0x3bc1d0`) reads were noted; the rest is B16 territory (I) |
| 0x3f (word) | script line count |
| 0x41 ... | script lines, each `u8 length` + `length` bytes (first byte = opcode) |

Words and longs in scripts are **big-endian** (`GetBuffToWord` `0x382128`, `GetBuffToLong` `0x38219c`, floats are the same
4 bytes reinterpreted).

Runtime arrays on `FieldClass` (all sized by the total event count): `+0xf3e0` header pointers, `+0xf3e8` line counts,
`+0xf3f0` per-event array of line pointers, `+0xf3d0` per-event **wait record**, `+0xf418`/`+0xf420` per-event **stack** of
frames and its depth (max **10**; overflow only logs), `+0xf3d8` map event count, `+0xf3f8` common event count.

### Boot conditions (header byte 8, `GetBootConditionName` `0x3d0788`) (V)

| Value | Name | Starts when (`CheckStartEvent`, `0x3d1b14`) |
|---|---|---|
| 0 | call_only | never by itself; only by CALL / common-event calls |
| 1 | select | trigger 0x1e `event_select` with this event's id (player taps/confirms on it) |
| 2 | active_hit | trigger 0x19 (player walks into it) |
| 3 | passive_hit | trigger 0x1a (it touches the player) |
| 4 | auto | every tick that its appear conditions hold (it is started once per tick it is idle) |
| 5 | parallel | like auto, but runs as a non-blocking ("sync" = 1) event, in parallel with play |
| 6 | range_in_trigger | trigger 0x1b: player finished a step inside its rectangle (`CheckRangeEvent`, `0x3b528c`) |
| 7 | range_in_always | trigger 0x1c: player inside the rectangle on any tick |
| 8 | range_in_select | trigger 0x1d: confirm key pressed while inside |

For 4 and 5 the start test is just `CheckEventAppear` with the event's own conditions; the event is pushed onto its stack
as soon as it is idle, so an auto event whose conditions stay true **re-runs every time it finishes** unless the script
sets a flag that makes the conditions false (I: this is how one-shot story events work).
Events are also not started at all while map flag 0x2000 is set (`FieldClass+0xdc35`; opcode MAP_FLAGS_CHANGE sets it).

### Appear conditions (V: `CheckEventAppear` `0x3d07e8` + its jump tables)

Six slots at header offsets 9, 14, 19, 28, 31, 34 (slot size = type byte + `s_AppearIndexMaxs` = 4,4,8,2,2,5 bytes).
A slot whose first byte is 0 is unused (passes). **All used slots must pass.** Slot position decides the kind:

| Slot | Kind | Bytes after the type byte |
|---|---|---|
| 0, 1 | flag | byte flag-array id (0..5), word flag index, byte wanted value (0 = must be clear, non-zero = must be set) |
| 2 | variable | byte var-array id, word index, long compare value, byte operator |
| 3 | item | word item id: passes if owned count > 0 |
| 4 | party member | word member id: passes if that character is in the party (any of party slots 0..4, control member, or count) |
| 5 | timer | long value `v`, byte mode on the field timer `T` (`FieldClass+4`): 0 `v<=T<v+15`, 1 outside that, 2 `T>=v+15`, 3 `T<v`, 4 `T>=v`, 5 `T<=v+15` |

Operators (variable slot, also `IF`, `CheckCondition` `0x3cd290`): 0 `==`, 1 and 8 `!=`, 2 `var > value`, 3 `var < value`,
4 `>=`, 5 `<=`, 6 `(var & value) != 0`, 7 `(var | value) != 0`.

`UpdateEventAppear` (`0x3d10a8`) re-evaluates all conditions and shows or hides each character event's sprite
(character flag 0x4000); it runs at the start of `MoveEvent(all)` and again when a command changes flags
(`FieldClass+0xf494` bits set by opcodes 3, 4, 6, 8, 0x17, 0x18, 0x6b, 0x6f, 0x71).

## Flags and variables (V)

Flag arrays (32-bit words, bit index = flag index; `GetFlagValue`/`SetFlag` `0x3cc1e8`/`0x3cc284`, sizes `s_FlagSizes` =
4, 16, 3, 16, 1, 1 words). `g` = the 0..5 "group" index at `FieldClass+0xe474`:

| Type | Location | Size |
|---|---|---|
| 0 | `FieldClass+0xe478` | 128 flags, global |
| 1 | `FieldClass+0xe494 + g*0x40` | 512 flags per group |
| 2 | `FieldClass+0xe488` | 96 flags, global |
| 3 | `FieldClass+0xe614 + g*0x40` | 512 flags per group |
| 4 | `FieldClass+0xe794 + g*4` | 32 flags per group |
| 5 | `GameClass+0x1a174` | 32 flags, in the save data |

Variable arrays (32-bit ints, `GetVariable` `0x3cc3bc`, `SetVariable`, sizes `s_VariableSizes` = 128, 80, 32, 24, 8, 8):

| Type | Location | Count |
|---|---|---|
| 0 | `FieldClass+0xe7ac` | 128 |
| 1 | `FieldClass+0xea2c + g*0x140` | 80 per group |
| 2 | `FieldClass+0xe9ac` | 32, **the script work registers** |
| 3 | `FieldClass+0xf1ac` | 24 |
| 4 | `FieldClass+0xf20c + g*0x20` | 8 per group |
| 5 | pseudo variables | 0 = `GameClass+0x19fe0` (scenario), 2 = group `g`, 3 = `+0xe464`, 5 = `+0xe468` (countdown), 6 = byte `+0xdc36`, 7 = `+0xe46c` (countdown); others derived (see `GetVariable`) |

Type 2 is also what "indirect" operands read: opcodes carry a bit mask (usually byte 1, 2 or 3); where a bit is set, the
matching 1- or 2-byte operand is an index into type 2 and the operand value is `register[index]` (`ReadScriptVariableParamsOfShort`
`0x3d5944`: one mask byte, then N big-endian words). A common event returns its result in type-2 register 0
(`GetResultCommonEvent` `0x3d203c`, `CheckResultCommonEvent` `0x3cfce0`: result == 1).

`IF`/`GetReference` (`0x3ccf6c`) operands are (type, a, b, c): 1 flag, 2 constant (`c != 0`), 3 variable, 4 character field
(`GetReferenceChara`), 5 party, 6 event, 7 item, 8 battle, 0xb misc (field timer, play time, key state), 0xe map position,
0xf random (uses `GameClass::Rand`), 0x10 packed position, 0x11 map, 0x12 encounter table. Operand types 4..0x12 were
listed, not each decoded.

## Interpreter (V)

### Event record and per-tick loop

`PushEventInfo(root, state, sync, eventIndex, line)` (`0x3d197c`) pushes a frame on event `root`'s stack. A frame is an int
record: `[0]` 1 = live, `[1]` root index, `[2]` is-common-event, `[3]` state, `[4]` sync flag, `[5]` event index being run,
`[6]` next line. The event stack lets CALL nest (max depth 10).

`MoveEvent(root, ...)` (`0x3d23d8`, per event):
1. If not blocked by map flag 0x2000 and `CheckStartEvent` is true, push a frame `(state 0, sync = (boot == parallel))`.
2. Pop the top frame and loop (stops early if a scene change is pending) on its state:

| State | Meaning | Action |
|---|---|---|
| 0, 1 | run | 1 = execute one line via `MoveEventScript`, result becomes the new state |
| 2 | push-and-wait | re-push itself as state 3 and return |
| 3 | waiting | `MoveWait(wait record)`; when it reports done, state continues as 1 |
| 4 | returned from CALL | pop the next frame, continue as 1 |
| 5 | finished | pop; if root stack empty the event ends |

`MoveEventScript` (`0x3d2608`): clears the command result block, sets "advance by 1", runs `MoveScript` on line `pc`, and
interprets the **command result block** at `FieldClass+0xf428`:

| Field (int index from `+0xf428`) | Meaning |
|---|---|
| `[4]` (`+0xf438`) next-line mode | 3 = pc+1 (default set before each command), 1 = jump to `[5]`, 0 = jump to `[6]`, 4 = end of script, 2 = stay |
| `[7]` push flag, `[8]` event index, `[9]` line | CALL: push the return frame (current event, line `pc`) then the callee at `[9]`; returns state 4 |
| `[0xb]` wait flag, `[0xc]` wait kind, `[0xd]` wait param | start a wait (`SetWait`) and return state 2 |
| `[0xe]` mode-change flag, `[0xf]` field mode, `[0x10]` force flag | request `SetNextMode(mode, root-or-0)` only when force is 1 or the event is not sync |
| `FieldClass+0xf494` bits | "conditions may have changed" -> `UpdateEventAppear` |

When the event's line pointer runs past the line count the result is "finished" (state 5).

Field main modes used by waits (names from `GetModeName` `0x3b2408`): `0x20000 main_main` (player walks), `0x20100
main_wait` (input frozen while the root event in `FieldClass+0xc28` is waiting; `ModeMain` returns to `main_main` when
`IsRootEventWait` is false), `0x20101 main_select` (choice window), `0x30000..0x30007` menu pauses, `0x40000` battle,
`0x50000` connect, `0x60000/0x60001` scene pause, `0x100000` end to title.

### Wait kinds and triggers (V: `UpdateWait` `0x3c22c4`, `MoveWait` `0x3c210c`, `GetWaitName` `0x3c2044`)

Wait kinds: 1 frame (param = ticks, counts down in `UpdateWait`), 2 key, 3 fade, 4 yes_no, 5 select, 6 item_select,
7 battle, 8 message, 9 sentence, 10 connect, 11 bgm_fade (param = ticks), 12 flash, 13 palette, 14 shake, 15 effect,
16 over_effect, 17 chara_move, 18 chara_action_all, 19 oblique, 20 menu_pause, 21 map_zoom, 22 sound (done when BGM stops).
`WaitTypeToTriggerTypes` maps each kind to the trigger type that satisfies it.

Trigger types (`GetTriggerName` `0x3c2c8c`, index = type): 1 wait_end, 2 key_push, 3 key_trigger, 4 fade_end, 5 fade_out_end,
6 fade_in_end, 7 select_end, 8 battle_end, 9 message_end, 10 sentence_end, 11 connect_end, 12 bgm_fade_end, 13 flash_end,
14 palette_end, 15 shake_end, 16 effect_end, 17 over_effect_end, 19 player_move_end, 20 actor_move_end,
21 actor_action_all_end, 22 auto_move_end, 23 control_move_end, 24 oblique, 25 active_hit, 26 passive_hit,
27 range_in_trigger, 28 range_in_always, 29 range_in_select, 30 event_select, 31 resume, 32 menu_pause_end, 33 map_zoom_end.

The queue is `FieldClass+0xf2cc` (count) / `+0xf2d0` (pairs, max 0x20; overflow only logs). Systems add triggers
(`AddTrigger` `0x3b4234`: message closed, select chosen, menu finished, battle end `SetTriggerBattleEnd`, palette,
sound, effect, key). In `MoveMainProcess` the order is `CheckRangeEvent`, `MoveEvent` (consumes), then the queue is
emptied (V by reading the shifting loop; it removes every entry each tick), then `MoveChara`, `MoveMessage`,
`MoveSentence`, ... so a trigger added in tick N is seen by events in tick N+1 and then dropped.
A **select/yes-no** wait is special: on its trigger, `MoveWait` jumps the script to the line stored for the chosen entry
(`FieldClass+0x3a8 + 8*i`, line at `+0x3ac`).

### Opcode table (V: names from `GetScriptCodeName` `0x3d07b0`, behaviour from `MoveScript`; "-" = not in the table)

Waits listed are the ones set by the opcode itself (none = continues immediately). `[b..]` are operand byte offsets.
Operand masks mean "indirect through register".

| Op | Name | What it does (key operands) | Wait |
|---|---|---|---|
| 0x00 | MESSAGE | `SetMessage` (`0x3c45bc`): text id word [1], auto-close ticks word [4], flags [3] [6] (bit4 = system-message source instead of the map text list, bit6 = wait for close), position [7]; opens the text window | kind 8 -> mode main_wait, only if bit6 of [6] |
| 0x01 | SENTENCE | free-floating text (`ScriptSentence` `0x3c662c`, up to 16 slots stride 0x48): text word [1], then position/colour/timing words | kind 9 if the slot's wait bit is set |
| 0x02 | MAP_NAME | show/hide map name banner (`FieldClass+0x5b1`, word [2] = duration) | no |
| 0x03 | VARIABLE | arithmetic on a variable: `SetReferenceVariable` (type, index, op, operands) | no |
| 0x04 | FLAG | `SetReferenceFlag` (type, index, value) | no |
| 0x06 | TIMER | start/stop/set the field timer (`FieldClass+0..8`): action [1] (0 set, 1 stop, 2 start), up/down [3], value = minutes*900 + seconds*15 | no |
| 0x07 | MONEY_ADD | `GameClass::AddMoney` (long [2], indirect if [1]) | no |
| 0x08 | ITEM_ADD | `GameClass::AddItem(item, count)` | no |
| 0x09 | EQUIP | equip/unequip item on member slot (`MenuClass::Equip/UnEquip`), may auto-unequip the other hand | no |
| 0x0b | JOB_CHANGE | `GameClass::ChangeJob` if learned | no |
| 0x0d / 0x0e / 0x6d | ABILITY / MAGIC / JOB_CONTROL | learn or forget (per member or global) | no |
| 0x10 / 0x11 | MEMBER_HP / MP_CONTROL | set/add HP or MP of a member (`SetMemberHp/Mp`) | no |
| 0x12 | MEMBER_CONDITION_CHANGE | add/remove status flags (member field `+0x120`), or all 8 | no |
| 0x13 | RECOVER | full heal of one member or all (HP 9999 / MP 999 clamped to max) | no |
| 0x14 | ENTRY_SET | build the entry-candidate list (`InitEntryPartyMember`, `AddEntryPartyMember`) | no |
| 0x16 | PARTY_EDIT | open the party edit menu | kind 20, mode 0x30001 |
| 0x17 | PARTY_SET | clear all 8 slots, set 5 members (id, flag pairs) | no |
| 0x18 | MEMBER_ENTRY | add/remove one member (`SetPartyMember`/`RemovePartyMember`) | no |
| 0x1a | MEMBER_ANIME_CHANGE | member's field sprite sets (`GameClass+0x1a236/0x1a239 ...`) | no |
| 0x1b | LOOK_CHARA_CHANGE | camera follows the given event character | no |
| 0x1f..0x24 | CHARA_SPEED / POSITION / VISIBLE / OFFSET_X / OFFSET_Y / HIT | per-event-character settings (event id byte [1]; position uses x, y, layer, dir with a 6-bit indirect mask) | no |
| 0x25 / 0x26 | EFFECT / EFFECT_STOP | `AddEffect` at a character or screen position; stop by observe id | kind 15 if flagged |
| 0x27 / 0x28 / 0x29 | PALETTE / PALETTE_STOP / PALETTE_SET | palette tint (`SetPaletteChange`, `PaletteCtrlClass`) | kind 13 if flagged |
| 0x2a | FADE | `SetFade` (direction, speed, colour, ticks) | kind 3 if flagged |
| 0x2b | FLASH | screen flash colour (`FieldClass+0x38/0x3c`) | kind 12 |
| 0x2c | SHAKE | `ScriptShake` (`0x3c5940`) | kind 14 if started |
| 0x2e | MAP_SCROLL | set scroll target of a layer | no |
| 0x2f | MAP_WRITE | rewrite a rectangle of tile or attribute cells of a layer (`FieldClass+0xdc40` layer table, 0x28 bytes each) | no |
| 0x30 | EXTRA_OBJ | byte flag `FieldClass+0x5b0` | no |
| 0x31 | WINDOW_CLOSE | closes the message window (`SetMessageNextMode(0)`) | no |
| 0x32 | WAIT | wait `word[1]` ticks | kind 1 (mode main_wait only for non-sync events) |
| 0x34 | BGM_FADE | `SoundCtrlClass::BGMFadeSet` | kind 11 if flagged |
| 0x35 / 0x36 / 0x75 | BGM_PLAY / SE_PLAY / JINGLE_PLAY | `SoundCtrlClass::ReserveBGM/SE/JINGLE` (BGM id < 100) | no |
| 0x37 / 0x38 | BGM_STOP / SE_STOP | | no |
| 0x39 / 0x3a | ENCOUNT_BGM_CHANGE / ENCOUNT_RATIO_CHANGE | `FieldClass+0xae8` / `+0xad0` | no |
| 0x3b | YES_NO | opens a yes/no box; yes = next line, no = line word [4] | kind 4 -> main_select |
| 0x3c | DIVERGE | n-way choice (count [2], pairs of text id + target line) | kind 5 -> main_select |
| 0x3d | IF | `ScriptIf` (`0x3ccd10`): compares two references with an operator; **false jumps to line word [0x18]**, true falls through | no |
| 0x3f / 0x40 | GOTO / GOTO_RANDOM | jump to line word [1] / to one of n listed lines using `GameClass::Rand` | no |
| 0x41 | MAP_CHANGE | `SetMapChangeSelect(mapId, layer, x, y, dir)` (5 words with a mask byte at [1]) then the field re-inits (type "select" = mode 0x10000) | no |
| 0x42 | VIEW_MODE_CHANGE | 2D/3D view | no |
| 0x43 | OBLIQUE | camera tilt | kind 19 if flagged |
| 0x4f | SHOP | `ScriptShop` (`0x3bcc70`) | kind 20 -> 0x30002 |
| 0x50 | ENCOUNT | `ScriptEncount` (`0x3bcd6c`, see STATE.md) starts the battle | kind 7 -> mode 0x40000 (battle pause) |
| 0x51 | SAVE | save screen | kind 20 -> 0x30005 |
| 0x52 | WEB_CONNECT | builds a string (web link); no connect started here | no |
| 0x53 / 0x61 | CERTIFY / DOWNLOAD | `SetConnectCertify` / `SetConnect` (store/online) | kind 10 -> 0x50000 (not reachable in normal play per JNI.md) |
| 0x54 | QUIT_TITLE | forced mode change to 0x100000 (end to title) | no |
| 0x55 | GAME_CLEAR | moves the player to a position on a map, then opens the clear screen | kind 20 -> 0x30006 |
| 0x56, 0x65, 0x6a | COMMENT / IF_END / LABEL | no-ops (see above) | no |
| 0x57 | EXIT | end of this script (mode 4) | no |
| 0x5a | EVENT_ANIME_CHANGE | swap a character event's sprite/animation (`LoadCharaImage`, `SetCharaCommand`) | no |
| 0x5e | TELEPORT | `GameClass::DegeonReset(...)` | no |
| 0x64 | MAP_FLAGS_CHANGE | set/clear the 10 map flag bits at `FieldClass+0xdc28` (e.g. 0x2000 = events disabled) | no |
| 0x66 | CALL | call event id word [2] at line word [4]; returns when it finishes | stack push |
| 0x67 | KEY_INPUT | wait for a key/button spec (long [1]) | kind 2 |
| 0x68 / 0x69 | CHARA_ACTION / CHARA_ACTION_WAIT | give a character a command list; wait for its actions | kind 18 for 0x69 |
| 0x6b | VARIABLE_SET_LIST | set many variables (type [1], count [2], `word index, long value` pairs) | no |
| 0x6c | NAME_INPUT | `SetMenuNameInput(titleTextId, defaultTextId, memberIndex, flag)` -> name entry menu | kind 20 -> 0x30003 |
| 0x6e | FOG_CONTROL | `FieldClass+0xf9d0` | no |
| 0x6f | PARTY_MERGE | `GameClass::MargePartyData` | no |
| 0x70 | MENU_FLAGS_CONTROL | enable/disable 11 menu items (`GameClass+0x3447c` bits) | no |
| 0x71 | PARTY_INFO_SWAP | `SetUsePartyNumber`, `SetUseItemBagNo` | no |
| 0x72 | MAP_ZOOM | `SetMapZoom` | kind 21 if flagged |
| 0x73 | MEMBER_JOB_POINT_CONTROL | `AddJp` | no |
| 0x74 | (unnamed in the table) | `SetEncountEffect(type)`, sets the battle-transition effect | no |
| 0x76 | HELP | help dialog | kind 20 -> 0x30004 |
| 0x77 | SOUND_WAIT | wait until BGM stops (or scene-pause variant) | kind 22 / 23 |
| 0x78 | MESSAGE_WAIT | wait while a message is shown | kind 8 / 23 |
| 0x79 | MEMBER_NAME_CHANGE | copy a text string into a member's name (`GameClass+0x1a180 + 0x4c4*i`, 0x30 bytes) | no |
| 0x7a | CHARA_PARAM_CHANGE | bit-masked set of character flags and parameters | no |
| 0x7b / 0x7c | PARTY_MEMORY_PARAM / MEMBER_LEVEL | `SetPartyMemoryParam`, `SetMemberLevel` / `GameClass::SetLV` | no |
| 0x96 | SCREEN_FILTER | stores filter parameters at `FieldClass+0xdb88..` | no |
| 0xa0 / 0xa1 | SCRIPT_SYSTEM_BUTTON_SET / ERACE | add/remove an on-screen script button (`AddScriptButton`, `0x3d5c54`) | no |
| 0xaa | SCRIPT_SYSTEM_VIEW_WORLD_MAP | opens the world map | kind 20 -> 0x30007 |
| 0xab | SCRIPT_EQUIP_DISABLE_FLAG_SET | member field `+0x1a1d8` | no |

Opcodes with the name "empty" (0x05, 0x0a, 0x0c, 0x0f, 0x15, 0x19, 0x1c-0x1e, 0x2d, 0x33, 0x3e, 0x44-0x4e, 0x58, 0x59,
0x5b-0x5d, 0x5f, 0x60, 0x62, 0x63, 0x7d-0x95 ...) are unused (same invalid bucket).

## Common events and item events (V)

`CallCommonEvent(id)` (`0x3d1f88`) pushes the common event with that id; `ExecuteCommonEvent` (`0x3d1ef0`) also runs it to
completion in the same call (`MoveEvent(idx, true)`); `CallItemEvent(item)` (`0x3d1d94`) sets flags in type-0 flag array
(bits from the item/player bytes of `GameClass+0x44c90`) and runs the common event whose id is `word[0xc of constants] |
player byte`. These are used by the menu (item use) and by `GetResultCommonEvent` style checks (e.g. "can this be
used/equipped here").

## Text window flow (V: `SetMessage`, `MoveMessage` `0x3c4c3c`)

Message source: `GetMessageData(0, id)` reads the per-scenario **`msg<scenario>.dat`** string list
(`GameClass::ReadStoryMessageData` `0x3e07d4`; header = big-endian u16 string count; strings loaded language-aware via
`LoadMessageData_UTF8`, which TEXT.md covers); source 1 reads the system-message table. Display state at
`FieldClass+0x340`: 0 closed, 1 opening, 2 page in, 3 waiting for a page-turn key, 4 closing, 5 timed advance.

- Text appears per tick with one of five styles (instant, whole line, 2 chars per tick, 1 per tick, every other tick),
  limited to `GameClass+0x44c90` constants (rows per page byte `+0x70`, speed bytes).
- A press (key mask `0x1f03fe`) or a tap on the screen speeds up and then turns the page; the last page closes the window.
- Closing (state 0 or 4) **adds trigger 9 message_end**; a yes/no or n-way choice adds trigger 7 select_end with the choice.
- For a script that waits (kind 8) the player is therefore blocked until a tap/key closes the window, unless the
  auto-close tick count (word [4]) is non-zero (then the window closes itself after that many ticks).
- **Test shortcut for A:** pressing the confirm key or tapping the screen is enough; a host that injects one tap per
  second would step through the opening story text.

## Name entry (V code, I for the exact on-screen layout)

`NAME_INPUT` (0x6c) -> `SetMenuNameInput` (`0x3be0d0`): copies the default text, the member's current name and the title
into `MenuClass+0x5b0..0x5e8` (`MenuClass::Set_NameInputData` `0x409c30`; member index `memberIndex`, name stored at
`GameClass+0x1a180 + 0x4c4*member`, 0x30 bytes). The field mode becomes `0x30003` (menu_pause_name_input), which runs
`MenuClass::NameInputFunc` (`0x401c50`) each tick:

1. Idle: a touch press on the name field creates `MtxTextInputControl` and calls Java **`createEditText(currentName, 6)`**.
2. Active: every tick calls Java **`isEditTextExec()`**; when it returns false the next call fetches **`getEditText()`**.
   A null string becomes `""`. The result replaces the working name only if `Length < 7` (counted in game characters).
3. Buttons: id **0x162** resets the field to the default name (plays SE 1); id **0x163** is OK: with an empty name it plays
   SE 3 and **does not leave**, otherwise it plays SE 2, copies the name into the member (0x30 bytes) and finishes.
4. On finish `ModeMenuPause` (state 0x30100 -> 0x31000) sets a flag, adds trigger 32 menu_pause_end, and returns the field
   to `main_main`; the event's menu_pause wait is satisfied and the script continues.

What A must do: either **return a non-empty string from `getEditText`** (or tap button 0x162 first) and then tap
button 0x163. If the host skips the Java box entirely, button 0x162 followed by 0x163 yields the default name. Button
positions come from the name-input menu layout (`MenuClass::DrawNameInput` `0x40f4ac`); not measured.

## From the opening story to the first field (I)

New Game -> `FieldMapStart(startMapId)` (FLOW.md) -> `LoadMap` loads the map events -> auto/parallel events whose
conditions hold start on the first `MoveEvent`. The opening text is almost certainly MESSAGE/SENTENCE/FADE/BGM opcodes of such
events, ending in `MAP_CHANGE` (0x41) to the first playable map, which `SetMapChange` loads with a fresh `LoadMap`
(player placed via `InitPlayer(layer, x, y, dir)`; a `-1` layer takes the map's own start position). The data of the first
map was **not decoded**, so the exact event ids, the position of NAME_INPUT, and the first `MAP_CHANGE` target are unknown.
A cheap way to learn them is to dump the loaded event tables from a running build (`FieldClass+0xf3e0`, count `+0xf3d8`
+ `+0xf3f8`) and log each executed `(event id, line, opcode)` from `MoveEventScript` (`0x3d2608`).

## Open points

- The field timer is incremented once per `MoveTimer` call but displayed as seconds = `T/15`: either the field logic
  really runs 15 times per second or the units are ticks and the display is wrong; not resolved (TIMING.md says the
  main tick is 30 Hz).
- The first dozen operand types of `GetReference` beyond the ones listed were not read.
- Per-opcode operand layouts above are summaries; the ones A needs for a given scene should be re-read from
  `MoveScript` (`0x3d292c`, 1831 lines in the Ghidra export) rather than trusted for exact byte offsets.
