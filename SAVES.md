# Saves (B5)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified in code, **I** = inferred.

## Files (V)

Both live in the save directory the Java side supplies, and are read and written with plain stdio
(`fopen` `rb`, `wb`, `rb+`).

| File | Size | Contents |
|---|---|---|
| `save.bin` | 260,000 | system settings, 15 slots, suspend save |
| `ffl.bin` | 256 | install UUID as a NUL-terminated string |

- **`makeSaveFile(name, size)` (`0x381134`) overwrites the file with zeros if its size differs.** An
  imported, truncated or edited save of the wrong length is wiped at boot. A save importer must check the
  size is exactly 260,000 and back up before writing.
- `ffl.bin`: `GetUUID` (`0x38004c`) reads it; if empty it asks Java `CreateUUID()` (the text of a random
  UUID, as bytes) and writes it back.

## `save.bin` layout

| Offset | Size | |
|---|---|---|
| 0x0000 | 0x40 | System block, cached in memory (`GameClass+0x17570`). Starts with `FJ00` (V); byte 0x0d = last slot loaded (V) |
| 0x0040 | 0x40 | Single bytes written straight to disk by `Save(pos >= 0x40)` (V); meaning not traced |
| 0x0080 | 15 x 0x3b5c | Save slots |
| 0x37ae4 | 0x5a9d | Suspend save (treated as slot index 15) |
| 0x3d581 | to end | no accesses found (I) |

- System-block changes set a dirty flag and are flushed by `GameClass::run`.
- Slot (0x3b5c bytes): byte 0 = status, 3 = valid, 0 = empty; checksum at +0x3b5b = low byte of the sum of
  bytes 0 through 0x3b5a, byte 0 included (V, corrected in B18: `GetGameData` `0x3f149c` starts its
  accumulator at 3, read from the constant at file offset 0x6fb20, so it is 3 plus the sum of bytes
  1..0x3b5a, which equals the sum from byte 0 that `SetGameData` computes). Multi-byte fields are big-endian (V). Deleting a
  slot writes only the status byte (V).
- Cloud upload (`MakeUpLoadData`, `0x3e1b80`) takes the 15 slots, sets bit 0 of byte 2 in each, and uses a
  checksum that also covers byte 0. Not needed while cloud is stubbed (I).
- The slot field contents were not traced.

## Load failure and the C++ throw (V)

`loadSaveFile(name)` (`0x38123c`) returns a heap copy of the whole file, or throws an `int`: 1 cannot open,
0x65 short read, 0xca out of memory. The only C++ handler is in the `render` JNI function (`0x41b50c`):
it turns the int into a Java `SaveFileException` with the text `Error Code N`, and Java shows an error
dialog and stops the game.

So the throw is not part of normal flow, **but that only holds while both files exist and read correctly**
(they are created at start-up before they are read). If a throw does happen, reaching that handler means
unwinding across recompiled frames, which the runtime cannot do. A **host override of `loadSaveFile`**
(`0x38123c`) is what removes the need for an unwinder: on failure either return a fresh zeroed buffer of the
expected size (260,000 for `save.bin`, 256 for `ffl.bin`) or show the error itself and exit. Prefer showing
the error: a zeroed `save.bin` buffer looks like an empty save, and the next write could land on a real file
that was only briefly unreadable (I). The usual cause would be an unwritable or missing save directory.
Overriding `__cxa_throw` (`0x41b9b4`) instead can only report and exit; its other users are `operator new`
failures and `__cxa_call_unexpected`.

# B18: when saves are written, slot layout, loading, importing

Written 2026-12-07 by worker B (B18). Addresses are image offsets (Ghidra address minus 0x100000). **V** = read in
code, **I** = inferred. All of this is plain stdio; Java is not involved in writing (see 1.4).

## 1. Who writes what, and when

### 1.1 Low-level writers (V)

| Function | Address | Does |
|---|---|---|
| `saveFile(name, buf, len, cb)` | `0x3816a8` | `fopen(dir + "/" + name, "wb")`, write `len`, close (whole-file rewrite) |
| `saveFile(name, buf, off, len, cb)` | `0x381778` | `fopen("rb+")`, `fseek(off)`, `fwrite(len)` (partial rewrite; silently does nothing if the open fails) |
| `GameClass::saveData(name, off, buf, len)` | `0x3ad700` | thin wrapper over the 5-arg `saveFile`; returns 1 even when the file was missing (the callers' success flag is therefore weak, I) |
| `makeSaveFile(name, size)` | `0x381134` | create a zero-filled file when the size differs (boot, see Files above) |

The save directory is the Java `getDataPathBytes()` text, copied by `SetSaveDirectory` (`0x38090c`); the Java side
(`fflSaveDatas`) uses `getFilesDir()` for the same files (I that these are the same directory).

### 1.2 Callers of the writers (V)

| Path | Function | Writes |
|---|---|---|
| Boot step 1 | `GameClass::Initialize` (`0x3d7cfc`, the boot state machine; step 1 `makeSaveFile("save.bin", 260000)`, step 2 `CreateUUIDFile`, step 3 `InitSystemSaveBuffer`) | creates `save.bin` with zeros if size != 260000 |
| Boot step 5 | `GameClass::Initialize` | if the first 4 bytes of `save.bin` are not `FJ00`, writes them (through the cached system block) and flushes; then clears a scratch area `GameClass+0x16a18` (0x8e0 bytes) |
| System flush | `GameClass::FlushSystemSave` `0x3d8590` | writes the cached 0x40-byte system block to offset 0 when the dirty byte `GameClass+0x17580` is set (called from the main loop) |
| System byte | `GameClass::Save(pos, value)` `0x3d9a04` | pos < 0x40: change the cached byte (dirty); pos >= 0x40: write that one byte to `save.bin[pos]` at once |
| Slot save | `GameClass::SaveGameData(slot)` `0x3eddd4` | builds a 0x3b5c image with `SetGameData`, writes it at `0x80 + slot*0x3b5c`; on success sets system byte 0xd = slot (except slot 15) and refreshes the slot summary |
| Suspend save | `GameClass::SaveSuspendData()` `0x3f1c8c` | writes 0x5a9d bytes at `0x37ae4` (see 3) |
| Delete | `GameClass::DeleteSaveData(slot)` `0x3ee270` | writes one 0 byte at the slot start (status = empty) |
| Swap | `GameClass::SwapSaveData(a, b)` `0x3edef0` | slot reorder in the save menu: re-reads both slot images and writes them swapped |
| Title init | `GameClass::LoadSaveInfo()` `0x3e0c3c` | if system byte 5 != 3: zeroes the status byte of **all 16 slots** (offsets `0x80 + n*0x3b5c`), then sets system byte 5 = 3 |

### 1.3 Which UI path saves (V unless marked)

- **Manual save (the normal one).** In the field the system-menu "save" widget is shown only when
  `FieldClass::IsSaveMenuEnabled` (`0x3d05fc`) is true; the pause menu then reaches field mode `0x30005`
  (save) or `0x30006` (save with the "story server" title, scene mode 5), and `FieldClass::ModeMenuPause`
  (`0x3b3170`) calls `GameClass::StartSaveScene(mode)` (`0x3e1680`). Save scene modes in `GameClass+0x4e0d0`:
  **0 save, 1 load (title), 3 resume (title), 5 save with story title**. `SaveSceneExec` (`0x3d9d1c`) picks a
  slot (15 slots, list scrolls, one confirm dialog if the slot is already used), then `SaveGameData(slot)`.
  Other entries to a save scene: `MenuClass::InitMenuMode` case 10 (`0x3f6fa8`), `MoveConnectCertify` case 7
  (`0x3c1a84`, after a store dialog), title states 10/11 (`0x3daaf0`, load and resume).
- **Is saving allowed anywhere on the world map?** The code has no hard map test. `IsSaveEnabled`
  (`0x3cfbfc`) runs a **common event** (the event id is a word in the field data buffer at index 0xc ORed
  with a byte of the party record) and then reads the result variable `FieldClass+0xe9ac == 1`.
  `IsSaveMenuEnabled` also requires two flags (`+0xdc36`, `+0xdc31`) to be 0 and the menu button is only
  visible while the player is idle (`IsCharaActionWait`). So permission is **data**: the common event in the
  game's event pack decides per map and state. Not evaluated (I: the original lets you save on the world map
  and at save points; not checked in data). `IsE3Mode` (`PTR_g_IsE3Mode`) hides the button and the suspend
  save.
- **Auto suspend save.** `FieldClass::MoveMainProcess` (`0x3b43c4`) calls `SaveSuspendData` once per map
  entry (latch `FieldClass+0xfc23`, cleared in the field-init functions near `0x3c...` and `LoadMap`
  mode init) when `GameClass+0x19fe0` (scenario) != 0xe and not E3 mode. **So `save.bin` slot 15 always holds
  the last map the player was on; no menu action needed** (V for the call and the latch, I for the exact
  frame: it is in the branch taken once the entry fade is done).
- **Quit-and-save.** `MenuClass::SuspendFunc` (`0x401968`), the "suspend and quit" confirm: on yes calls
  `SaveSuspendData` then shows a done dialog; on the system-menu path it first calls `LoadSaveInfo`.
- `GameClass::Suspend` (`0x3d9a9c`, Android onPause) only pauses sound and, in battle, `BattleClass::Suspend`;
  it does **not** write a file (V). `GameClass::Resume` (`0x3d9b80`) just sets a redraw flag.

### 1.4 Java and `ffl.bin`

- No Java call writes the game's saves: `saveFile`, `makeSaveFile`, `saveData` are all native stdio (V by
  the callers table; the JNI methods the native code calls are listed in JNI.md and none is a save call).
- Java `net.gorry.fflcloud.fflSaveDatas` is a **reader/uploader** of the same format: `SAVEBIN_LEN = 260000`,
  checks magic `FJ00`, slot size 15196 (= 0x3b5c), slot data at 128, slot 15 = suspend, last slot at byte 13,
  slot status byte == 3, reads play time at slot+3 (BE32), party id at slot+5793, party member ids at
  slot+5794 + party*8, member name at slot+5985 + member*209 (length byte then bytes), exp at +6035, date
  bytes at slot+15072..15077. It also knows `save_cloud.bin` and `save_backup.bin` (same 260000 layout),
  which only Java touches. Java does **not** check the checksum.
- `ffl.bin` (256 bytes): created zeroed by `CreateUUIDFile` (`0x380010`); the UUID text is filled by
  `GetUUID` (`0x38004c`). Its only two users are the HTTP request builders in `PurchaseScene::Exec`
  (`0x415274`) and `PasswordScene::Exec` (`0x4173d0`) (campaign id and `xc=xu<uuid>`). **It is not stored in
  or checked against `save.bin`** (V: the save code paths above never read it).

## 2. `save.bin` layout (corrections and the slot map)

All multi-byte values in slots are **big-endian**. No encryption or XOR anywhere (V: `SetGameData` stores the
fields with plain byte/short stores and byte swaps). Total 260,000 = 0x3f7a0 bytes.

| Range | Content |
|---|---|
| 0x0000..0x003f | system block: `FJ00` magic at 0..3 (written by boot step 5 if missing; Java checks it, native only repairs it), **byte 5 = 3 means "initialised"** (else all slots are wiped by `LoadSaveInfo`, 1.2), byte 0xd = last slot saved/loaded; other bytes are settings, not traced |
| 0x0040..0x007f | single settings bytes written by `Save(pos >= 0x40)` |
| 0x0080 + n * 0x3b5c | slot n, n = 0..14 (15 slots), 0x3b5c = 15196 bytes each |
| 0x37ae4 | slot 15 = **suspend save**, 0x5a9d = 23197 bytes (= `0x80 + 15*0x3b5c`) |
| 0x3d581..0x3f79f | unused (8735 bytes, no accesses found) |

### Slot image (0x3b5c bytes), from `SetGameData` (`0x3f0d20`) / `GetGameData` (`0x3f149c`) (V)

| Offset | Size | Field (game state it mirrors) |
|---|---|---|
| 0x0000 | 1 | status: 3 = used, 0 = empty |
| 0x0001 | 2 BE | flags word (`GameClass+0x1a170`; bit 0 cleared on every save, bit 0 of byte 2 is set by the cloud upload builder) |
| 0x0003 | 4 BE | play time in seconds (`GameClass+0x1a130` is milliseconds, divided by 1000 on save, multiplied on load) |
| 0x0007, 0x000b, 0x000f | 3 x 4 BE | three counters (`GameClass+0x21488/8c/90`; I: gil/step/battle style counters; the first is also shown in the slot list) |
| 0x0013 | 1 | scenario (`GameClass+0x19fe0`) |
| 0x0014 | 1 | max scenario reached (`GameClass+0x19fe4`) |
| 0x0015, 0x0017 | 2 x 2 BE | bit sets (`+0x1a178`, `+0x1a174`; `+0x1a178` gets bit `scenario & 0x1f` set on every save) |
| 0x0019..0x001d | 5 | option bytes (`GameClass+0x1a14c..0x1a15c`) |
| 0x001e, 0x001f | 2 | `App+0x42d28`, `App+0x35bb8` (not traced) |
| 0x0020 | 1 | selected item bank 0..2 (`GameClass+0x21730`); bank pointers at `+0x25338/0x25340` are derived from it on load |
| 0x0021 | 3 x 0x780 | 3 item banks: each 640 bytes then (at +0x280) 640 BE16 values; bank b at 0x21 + b*0x780 for the byte arrays (0x21, 0x7a1, 0xf21) and 0x2a1, 0xa21, 0x11a1 for the BE16 arrays (I: item id/count tables) |
| 0x16a1 | 1 | **current party index** |
| 0x16a2 | 3 x 8 | party member id lists, party p at 0x16a2 + p*8 (0xff = empty, V from the Java reader and `LoadSaveSlotInfo`) |
| 0x16c0..0x16c7 | 3 + 5 | misc bytes (`GameClass+0x2172c..e`, `+0x4deb4..c4`) |
| 0x16c8 | 3 x 0x20 | 3 blocks of 32 bytes (`GameClass+0x21494 + i*0x20`) |
| 0x1728 | 3 x 0x10 | 3 blocks of 16 bytes (`+0x214f4 + i*0x10`) |
| 0x1758 | 3 | `GameClass+0x21524..26` |
| **0x1761** | 24 x 209 (0xd1) | **member records** (24 characters, `ReadMemberData`/`SetMemberData`, 0x4c4 bytes each in memory at `GameClass+0x1a180`). Name = length byte then text (0x1761 + i*0xd1), exp BE32 at record+50 (V from Java) |
| 0x2af9 | 2 BE | map-name index (`App+0x35684`), used for the slot list text (`LoadSaveSlotInfo` reads this) |
| 0x2bfa | 2 BE | **current map id** (`FieldClass+0xdc10`, i.e. `App+0x42ce0`) |
| 0x2c0a, 0x2c12, 0x2c1a, 0x2c22 | 4 x 1 | `App+0x35d40/44/48/50` (not traced) |
| 0x2c2a | 0xeaa | **event flags and variables**: `FieldClass::SaveData` (`0x3b0bac`) writes the flag groups in `SaveFlagTypes` and the variable groups in `SaveVariableTypes` as 32-bit BE values, six "bank" passes for the banked groups, then 1 byte (`FieldClass+0`, bit-masked) and a 32-bit value (`FieldClass+4`). All story progress (and for most things, "where am I in the plot") lives here |
| 0x3ad4 | 2 BE | `GameClass+0x25348` (not traced) |
| 0x3ad6..0x3ad9 | 4 | `GameClass+0x25354/4c/50`, `App+0x35ba0` |
| 0x3ada | 1 | constant 1 = "option block valid" |
| 0x3adb..0x3adf | 5 | BGM volume (`+0x1a138`), SE volume (`+0x1a13c`), `+0x1a140`, screen-fix flag (`+0x1a148`), `+0x1a144`; **applied on load** (volume setters and `SetFixScreen`) only when 0x3ada == 1 |
| 0x3ae0..0x3ae5 | 6 | save time, UTC from `gmtime`: year-1900, month 0..11, day, hour, minute, second |
| 0x3ae6..0x3b5a | | zeros |
| **0x3b5b** | 1 | **checksum**: low byte of the sum of bytes 0x0000..0x3b5a |

**Position and party for a test start.**

- Map id: slot + 0x2bfa (BE16). Party: slot + 0x16a1 (index) and the three 8-byte lists at 0x16a2; the
  member records at 0x1761. Plot progress: the flag/variable area at 0x2c2a.
- **A normal slot stores no x, y, layer or direction.** `SetGameData` never writes them (V: the only field
  data written are `SaveData`'s flags/variables and the map id). Position is part of the **suspend** image only
  (3). What the game does on a slot load: `FieldClass::FieldMapLoad` (`0x3afd90`) = `SetMapChange(type 1,
  mapId = FieldClass+0xdc10, layer = FieldClass+0xc70, x = +0xc74, y = +0xc78, dir = +0xc80, reload = false,
  wipe = true)`; those four fields belong to character record 0 (the player; table at `FieldClass+0xc68`,
  200 bytes per record, 64 records) and keep whatever they held in memory. In a fresh process they are 0
  (I), and `ModeInit` (case 0x10001) then runs `LoadMap` with `InitChara` + `InitPlayer(layer, x, y, dir)`
  (`0x3b65c0`). **Not found in static code where a loaded slot's player position is restored** (event
  scripts of the map may place the player from the saved variables; unverified, would need the event pack).
  Test it empirically (Load a real Android slot, read `FieldClass+0xc74..` after the map loads).
- Observed oddity (V from the disassembly): `SetGameData` stores the map-name word at **0x2af9**, but
  `GetGameData` reads its first word from **0x2afb** (and the map id from 0x2bfa in both). The loaded map-name
  index is therefore taken from two bytes that are never written (zero, I); harmless for loading.

## 3. Suspend image (slot 15)

`SaveSuspendData` (`0x3f1c8c`) builds 0x5a9d bytes: a normal slot image from `SetGameData` in the first 0x3b5c
(own status 3 and own checksum at 0x3b5b), then `FieldClass::SaveResumeData(buf, 0x3b5c)` (`0x3b15bc`):

- 64 character records, each serialised from a 50-field table `ResumeSaveInfos` (8 bytes per field: type
  0 = u8, 1 = u16 BE, 2 = u32 BE, and a second word that says whether `LoadResumeData` applies it) read from
  `FieldClass+0xc68 + n*200`; this holds the **player layer/x/y/dir** (record 0 at `+0xc70/74/78/80`) and
  every NPC's state;
- 64 x 0x20 bytes: for each record, 32 values of the 0x80-byte block selected by record field `+0x50`
  (`FieldClass+0x7a68 + sel*0x80`), stored as bytes;
- 1 byte: `FieldClass+0x9d78` (player record field 0x50);
- a **second checksum** at 0x5a9c = low byte of the sum of bytes 1..0x5a9b (note: not including byte 0).

Layout: 0x0000..0x3b5b normal slot image, then the resume part from 0x3b5c, ending at 0x5a9c. The tail
checksum at 0x5a9c is **not verified** by `LoadSuspendData` (V: it only calls `GetGameData`, which checks the
first checksum at 0x3b5b, then `LoadResumeData`); Java does not check it either.

## 4. Loading

- **Title buttons** (`SetTitleSceneSelectMode` `0x3e098c`, calls `LoadSaveInfo` every time it rebuilds the
  buttons): Resume (id 2) when `IsSusupendSaveEnable` (info array entry 15 valid); Load (id 1) when any of
  slots 0..14 is valid (`IsSaveEnable()` `0x3e0e08` ORs the per-slot "valid" ints at
  `GameClass+0x4e104 + n*0x28`).
- **Slot summaries** (`LoadSaveSlotInfo(slot)` `0x3f1db0` / `(slot, buf)` `0x3f1ea8`): status 0 = empty
  (accepted), 3 = fill the summary (scenario, flags, play time, member names/levels, map-name index), anything
  else = rejected (not listed). **The checksum is not checked here**, so a slot with a bad checksum is
  listed but fails when loaded.
- **Load** (`SaveSceneExec` mode 1, state 10): `GameClass::LoadGameData(slot)` (`0x3ee09c`) reads the whole file
  (`loadSaveFile`), copies the 0x3b5c bytes at `0x80 + slot*0x3b5c`, runs `GetGameData` (below) and, for slots
  0..14, stores the slot in system byte 0xd. Failure shows a message (`0xd28` dialog) and stays on the
  screen. Success shows the "loaded" dialog and state 0x1e runs `FieldClass::FieldMapLoad` (map change type
  1, field mode `0x10001`).
- **Resume** (mode 3): `LoadSuspendData` (`0x3ee190`) reads 0x5a9d bytes at `0x37ae4`, `GetGameData` on them,
  then `FieldClass::LoadResumeData(buf, 0x3b5c)` (`0x3b179c`) restores all 64 records and the 0x20 blocks, then
  state 0x1e runs `FieldClass::FieldMapContinue` (`0x3aff88`, map change type 2, `reload = true`, field mode
  `0x10002` -> `InitFlagAndVariableOfContinue` + `LoadMap`). With `reload = true` `LoadMap` skips `InitChara` and
  `InitPlayer`, so **Resume restores the exact player position, direction and all NPC states.** After both,
  `SetMapChange` does the wipe and `ModeChange(3)` (field).
- **`GetGameData` validity checks (all of them, V):** `buf[0] == 3`, and `buf[0x3b5b]` equals the low byte of
  `3 + sum(buf[1..0x3b5a])`. Nothing else is checked: no magic, no version, no bounds on scenario, map id,
  member ids or flag values (a wrong map id would be rejected later by `LoadMap`, which accepts ids between two
  words of the field data buffer at 0x89 and 0x8b, else the map is not loaded; I what then happens). Returns 0
  (load fails) or 1 after it has already **overwritten live game state field by field** (the verification is
  before any write, so a failed check leaves state untouched, V).

## 5. What a save importer from an Android install must keep

1. `save.bin` **exactly 260,000 bytes** (`makeSaveFile` zero-wipes any other size at boot: step 1 of the boot
   state machine, before anything reads it). Copy it byte for byte; do not re-encode.
2. Keep system byte 5 == 3 (else `LoadSaveInfo` at the title zeroes all slot status bytes) and the `FJ00`
   magic (else it is rewritten, harmless).
3. Slot data is unencrypted; the only integrity rule is status 3 + checksum 3 + sum(1..0x3b5a) at +0x3b5b. Any
   edit by hand (for tests) needs the checksum recomputed: `buf[0x3b5b] = (sum(buf[0:0x3b5b]) & 0xff)`.
4. `ffl.bin` is independent: do not import it, let the runtime create its own (256 bytes, UUID text). Nothing in
   the save checks it. (It only goes into purchase/password HTTP requests, which are stubbed.)
5. Back up before running: the game rewrites slot 15 on every map entry and the system block at title.
6. The Java side also keeps `save_cloud.bin` / `save_backup.bin`; they are not read by the native code (not in
   a native import).

## 6. Cheapest way for a test to reach the world map from a save

Ranked, cheapest first (nothing here was run):

1. **Resume from the auto suspend save (no code).** If a test run has reached the world map at least once, the
   runtime's own `save.bin` already holds slot 15 for that map (written on map entry, 1.3). Copy that
   `save.bin` as the fixture; later tests boot, tap **Resume** (button id 2, needs the second tap on the same
   button, FLOW.md) and land on the world map at the same position with the same NPC state. Cheapest and the only
   route with exact position (V from `LoadResumeData`/`FieldMapContinue`).
2. **Manual slot save + Load.** Save in the in-game menu on the world map (allowed when the common event says
   so, 1.3), then use title Load, slot N. Needs the position caveat in 2: the slot has no x/y.
3. **Host override: skip the title buttons.** From the title-ready state on the game thread call the same two
   functions the save scene uses, in this order: `GameClass::LoadSuspendData(this)` (`0x3ee190`, returns 1) then
   `FieldClass::FieldMapContinue(field)` (`0x3aff88`); for a slot: `GameClass::LoadGameData(this, n)`
   (`0x3ee09c`) then `FieldClass::FieldMapLoad(field)` (`0x3afd90`). `SetMapChange` itself requests the wipe and
   the mode change, so nothing else is required (I; `SaveSceneExec` state 0x1e additionally stops BGM twice and
   sets the wipe fields `GameClass+0x17618..0x17630`, which only affect the fade). `GameClass::this` is
   `**myApplet`, `field` = `App + 0x350d0` (see STATE.md for how the host gets them). Slot-info arrays are not
   required for the call itself.
4. **Direct map start without any save**: `SetMapChange(field, 0, mapId, -1, x, y, dir, ...)` from STATE.md.
   Story flags and party are then those of a new game, which the world map usually does not expect.

Unverified: whether a Load (slot) of a fresh process puts the player at a valid world-map position (2); which
maps allow manual saves (common event data); the meaning of the three counters, the 5 option bytes and the
item-bank values.

## B20. Flags/variables, member record, jobs, level table (answers for worker M, 12-07)

Written 12-07 by worker B from the code plus the extracted pack (`orig/obb`, `boot_data.dat`, `mpk*`). V = read in code or decoded from the
data, I = inferred. Event decoding used `docs/decomp/evdump.py` (reads the extracted pack; operand layouts in TRIGGERS.md section 0).

### B20.a Flags and variables at slot+0x2c2a

**Layout confirmed (V).** `FieldClass::SaveData` (`0x3b0bac`) writes, in this order, u32 BE words: flag type 1 (banked: 16 words x 6 groups),
flag type 2 (3 words, not banked), flag type 3 (16 x 6), flag type 4 (1 x 6); then variable type 1 (80 x 6), type 3 (24, not banked), type 4 (8 x 6);
then one byte (`FieldClass+0`, bit 0 forced 1 when bit 3 is set) and one u32 (`FieldClass+4`, the field timer). That is 201 + 552 words = 3012 bytes
+ 5 = 3017, exactly M's table (the type list is read from `s_SaveFlagTypes` / `s_SaveVariableTypes`; M read it from the binary, and the
sums match the code's word counts `s_FlagSizes` 4,16,3,16,1,1 and `s_VariableSizes` 128,80,32,24,8,8). **Not saved**: flag type 0 and variable
type 0 (128 flags / 128 vars, per-map scratch: `InitFlagAndVariableOfLoad` zeroes them on every load), flag type 5 (see below), variable type 2
(script work registers r0..r31) and type 5 (pseudo variables). `FieldClass::InitFlagAndVariableOfSelect` zeroes flag type 2 and variable type 3
at game start (`LoadStoryGameData` `0x3dfa2c`); they are *kept* by a save/load of the same scenario.

**Bit order inside a word (V, `SetReferenceFlag`):** flag index i of an array lives in word i>>5, bit i&31 (LSB = index 0) of the little-endian-in-memory
u32; the save stores each word big-endian. So `--flag T:G:I` is word `base + (G*words + I//32)*4`, bit `I%32` (M's `_word_off` does the same: OK).

**What picks the group (bank).** `FieldClass+0xe474` = the *group* `g`, 0..5, used by flag types 1,3,4 and variable types 1,4. At every scenario load
it is set to `scenario_table[scenario].group` (from `boot_data.dat`, decoded below):

| Scenario id (`slot+0x13`) | Name (Japanese, our gloss) | Group g |
|---|---|---|
| 0 | prologue / "Dawn chapter" | 0 |
| 1 | Dawn chapter (second file) | 0 |
| 2, 4, 6, 8 | Light chapters 1-4 | 1 |
| 3, 5, 7, 9 | Dark chapters 1-4 | 2 |
| 10 | Twilight chapter | 3 |
| 11, 12, 13(dummy), 14 (ending), 15 (challenger's house) | final chapter parts / ending / bonus | 4 |

Group 5 is reserved (never assigned by the table; a script can set the group register temporarily: `var5[2] = n`, scripts use 4 then 255 = "restore").
**So a save in scenario 0 uses group 0 only; M's `--flag 1:0:I` is the live one.** Scripts see only the current group; the other five groups stay in the save
(that is how the story keeps each chapter's flags).

**How the script addresses them (V).** Every flag/variable operand is `(type, index)`:
`FLAG` (opcode 0x04) = mask byte, words `flagType, index, action` (0 clear, 1 set, 2 toggle); `IF` / `GetReference` kinds: 1 = flag (array type, index),
3 = variable (array type, index), 9/10 = integer constant, 2 = bool constant, others read objects (see TRIGGERS.md section 0). Events carry appear
conditions on flag types 0..5 (`flag0[0]==0` is on almost every map's first auto event: it means "this map is just loaded", type 0 is per map).
Variable type 5 is pseudo: index 0 = **scenario id** (read and written; B21 correction: writing var5[0] alone does NOT switch scenario, the map loader compares var5[3] = `FieldClass+0xe464`, see TRIGGERS.md B21.2; `slot+0x13`), 2 = group, 4 = language
(`GameClass+0xc`, 5 reads as 1), 3/5/7 = countdowns, 6 = a byte flag. Flag type 5 = 32 bits at `GameClass+0x1a174`, stored in the slot header at **slot+0x17
(u16 BE: only bits 0..15 are saved)**; bit 10 hides the town shop NPCs when set (see TRIGGERS.md): leave it 0.

**Chapter / progress storage (V).**
- `slot+0x13` = current scenario id (`GameClass+0x19fe0`); `slot+0x14` = highest scenario reached; `slot+0x15` (u16) = bit set of scenarios saved in
  (`bit scenario&0x1f` set on every save); a chapter switch is done by the last event of the old scenario: for example scenario 0 map 2901 event 0 sets
  `flag5[0]`, a few flags of type 2 (1 and 0), `PARTY_SET`, then `var5[0] = 2` (to Light chapter 1) and goes to map 0 of the new scenario through the
  map-change helper (common event 260). Scenario 14 ("ending") makes `FieldClass::MoveMainProcess` skip the suspend save (check `scenario != 0xe`).
- Within a chapter, "where am I in the plot" is **only** the flag/variable words (types 1,3,4 banked; 2 global) plus the map id; there is no chapter counter.
- Because `LoadStoryGameData` loads the per-scenario map pack `mpk<scenario>_*.dat`, **the map id in the slot must exist in the slot's scenario**.
  Scenario 0 contains maps 0,1,2,9,100,101,200,300,301,400,450,500,501,503-508,600-609,700-702,800-803,900-906,1000-1016...: the world map is map 1.

**Opening of a new game, what it sets (V decoded from scenario 0).** New Game starts at map 0 (the start map id of scenario 0 is 0; scenario 14 would start at
map 1). In map 0 the event at tile (1,1) / (2,1) (range_in_always) are the opening shortcuts; they go to map 101 / 9 through the map-change helper. The real
story intro is map 300 (Dawn chapter, "Light" three-name entry) then 301 then map 1 (world map) at tile (66,84):

| Where | Persistent effect |
|---|---|
| map 300 ev 4 (start) | `flag1[65]` set (bank 0), cleared again at the end of ev 6 |
| map 300 ev 5 | `NAME_INPUT` of member 0, `flag2[0]` set, then the first scripted battle (formation 150) through common event 257 |
| map 300 ev 6 | `NAME_INPUT` member 1 -> `flag2[1]`; member 2 -> `flag2[2]`; `MEMBER_ENTRY` of ids 6 and 7; `flag1[65]` cleared; to map 301 |
| map 301 ev 1 | to map 1 (world map) layer 0, x 66, y 84, dir 1 |
| map 1 ev 0 (auto) | local flags `flag0[10..12]`, `flag0[50]`, `flag1[13]` clear, `flag1[70]` clear: nothing story-persistent |
| map 100 ev 1 | `MONEY_ADD 300` (a debug/start room) |
So **after the opening only `flag2[0..2]` (names entered) and the party/members are persistent**; everything else is later story. For a "past the
opening, before chapter progress" test save, set nothing: an all-zero bank 0 with `flag2[0..2] = 1` is what the intro leaves (I: the later events re-derive
the rest from zeros; M's all-zero fixtures work for towns and the world map, which is the V behaviour you saw).

### B20.b Member record (209 bytes at slot+0x1761+i*0xd1)

Source: `GameClass::SetMemberData` (`0x3f08ac`, writer) cross-read with `LearnMagic/LearnAbility/AddAp/AddJp/JobFunc/CreateJobList` (V). In-memory the
record is `MEMBER_STATUS`, 0x4c4 bytes at `GameClass+0x1a180+i*0x4c4`. Record offset = in-memory offset + noted delta.

| Rec offset | Size | Field (memory offset) | Meaning |
|---|---|---|---|
| 0x00 | 1 + 0x2f | name (0x00) | length byte, then bytes (buffer 0x30) |
| 0x30 | 1 | mem+0x34 | **current job id** (see job table below) |
| 0x31 | 1 | low byte of the int at mem+0x134 | not traced (I: a class/flag byte) |
| 0x32 | 4 BE | mem+0x38 | experience (level is derived on load by `GetLevel`, not stored) |
| 0x36 | 2 BE | mem+0x118 | current HP |
| 0x38 | 2 BE | mem+0x11c | current MP |
| 0x3a, 0x3c | 2 x 2 BE | mem+0x3c, +0x3e | not traced (I: HP/MP pair) |
| 0x3e | 1 | mem+0x120 (bits, bit 12 folded into bit 1) | status ailment bits |
| 0x3f, 0x41, 0x43, 0x45, 0x47 | 5 x 2 BE | mem+0x4e..0x56 | **equipment item ids** (slots 0 and 1 are the two hands, V from the battle equip-change code; `ChangeJob(.., true)` returns all five to the bag) |
| 0x49 | 1 | mem+0x58 | not traced |
| 0x4a..0x4f | 6 x 1 | mem+0x304..0x30e (u16, -1 stored as 0) | **equipped ability slots**: ids of the "passive ability" table (113 entries in `boot_data.dat`, see below); 0 = none. How many slots exist (mem+0x302) is derived from the job |
| 0x50..0x6f | 32 | mem+0x5c | **learned magic bitset** (256 bits, bit = magic id: byte id>>3, bit id&7; `LearnMagic`) |
| 0x70..0x7f | 16 | mem+0x9c | **learned ability bitset** (128 bits, ability id; `LearnAbility`/`IsAbilityLearn`) |
| 0x80 | 1 | mem+0xc0 (int, clamped 0..255) | **JP**. Gate: `mem+0xbc` bit 0 (set from `chara_set.dat`, not saved) |
| 0x81 + j | 40 x 1 | mem+0xc4+j | **job level of job j** (0..20; 20 = mastered, `IsJobAllMaster` tests `< 0x14`) |
| 0x95 + j | 20 x 1 | mem+0xd8+j | **job level cap of job j**: spending one JP in the Jobs menu (`JobFunc`) raises it by 1 (max 20) |
| 0xa9 + 2j | 20 x 2 BE | mem+0xec+2j | **AP progress** of job j toward the next job level (threshold = job table +0x2c+2*level); gaining it is `AddAp` after battles |

**The whole job section (0x80..0xd0) is written only for members with member index < 8** (`SetMemberData` tests the byte at mem+0x30 = own index). Members
8..23 (guests, scripted allies) store zeros there.

**Not stored (recomputed after load by `SetJobStatus`):** level, max HP/MP, base stats, the per-member magic row bits (mem+0x28c, used to filter
spells), slot counts. So editing only HP/MP/exp is enough; editing a bitset takes effect after the next `SetJobStatus` (any job change or level-up; a load
calls it for every member, V `GetGameData` path). Not verified by running.

**Where job availability really comes from (V).** Two independent gates, neither is the member's +0x81 byte:
1. **Party-wide learned-job bitset**: 3 bytes at **slot+0x1758..0x175a** (`GameClass+0x21524`; `LearnJob(id)` sets bit id, `IsLearnJob`, valid ids 0..19).
   `CreateJobList` (`0x3f907c`) shows job j (j >= 1) in a member's list iff bit j of this set is set **and** `job_table[j].memberMask (+0x10) & member.mem+0x32 != 0`
   (mem+0x32 = member class mask from `chara_set.dat`, not saved) **and** `mem+0xbc & 1`. To unlock jobs 1..18 for everyone who can use them write
   `fe ff 07` at slot+0x1758. Job 0 (Debugger) is never listed.
2. **Per member**: the job level cap (rec+0x95+j) and JP: a job can be selected when it is in the list; levels 1..cap are reachable by AP. A cap byte of 0 means
   level 0 only: set cap (rec+0x95+j) and level (rec+0x81+j) for the job to show non-trivial values.
   M's +0x81 was job 0's level (Debugger), which is why nothing changed: Freelancer (job 1) is +0x82, Warrior +0x83 ... (job id + 0x81).

**Job ids (V, `boot_data.dat` job table, 33 entries; names Shift-JIS, our gloss):** 0 Debugger, 1 Freelancer (すっぴん), 2 Warrior, 3 Monk, 4 Thief,
5 White Mage, 6 Black Mage, 7 Summoner, 8 Red Mage, 9 Dragoon (member mask 1), 10 Ranger (mask 2), 11 Bard (1), 12 Dark Knight (2), 13 Memorist (1),
14 Dancer (2), 15 Knight (1), 16 Ninja (2), 17 Sage (導師, 1), 18 Magus (魔人, 2), 19 "????" (hidden), 20-32 internal variants (no member mask). Masks: 3 = both
character classes, 1/2 = one class only (so a "mask 1" job is not offered to a "mask 2" member).

**Learned lists cheat sheet.** Learned magic of one member: set bit id in rec+0x50..0x6f. Magic "learned by everyone" (what a magic shop sells) is per item
bank: slot+0x16c8 + bank*0x20 (256 bits, `LearnMagicGlobal`, bank = slot+0x20). Global abilities: slot+0x1728 + bank*0x10 (128 bits, `LearnAbilityGlobal`).
`IsMagicLearn` / `IsAbilityLearn` accept either the member bit or the global bit. Magic ids (512 entries, name table in `boot_data.dat`): 4 Slow, 5 Silence, 6 Mini,
28 Poison, 29 Sleep, 30 Toad (the town magic shop stock, 300 gil each), 37 Aspir (MP damage), 298 Potion, 301 Ether (the items' effect "magics", item body bytes 9..10 BE).

### B20.b2 Where the level-from-exp table lives (V)

`GameClass::LoadBootData` (`0x3dd110`) loads **`boot_data.dat`** (209 MB pack, 169,752 bytes, plain). Header = 15 little-endian u32 section offsets after a
count (0xf) at +0: `+4` scenario table, `+8` magic (512 x 54 B + 2 strings each), `+0xc` passive abilities (113), `+0x10` command abilities (50), `+0x14` items
(640), `+0x18` jobs (33), `+0x20/+0x24` **level table [0x1b98a, 0x1be93)**, others (monsters, formations, text). `ReadLevelData` copies that range to
`GameClass+0x213f8` and hands the same bytes to Java `setupLevelTbl`. Format: **9-byte records, one per level index i (0..98)**; threshold(i) =
big-endian u32 formed by record bytes **7..10 of i** (it overlaps the first two bytes of record i+1: the file is laid out that way). Rules (V in
`GetLevel`, `AddExp`, `SetLV`): level = 1 + number of i in 1..98 with exp >= threshold(i); exp is clamped to threshold(98); `SetLV(n)` sets exp = threshold(n-1).
Max level 99. Sample thresholds: LV2 45, LV10 1555, LV20 14,014, LV30 74,278, LV40 219,480, LV50 522,442, LV60 1,199,933 (M's "1,200,000 = LV 60" matches),
LV80 4,581,634, LV99 11,315,479. Bytes 2..3, 4..5 and 6 of each record are per-level growth parameters (`GetLvParam` 0,1,2; I: HP, MP and a third stat).

### B20 open points
- Fields at rec+0x31, 0x3a, 0x3c, 0x49 untraced; the exact slot order of the five equipment ids beyond "0 and 1 are hands".
- The level/stat formulas inside `SetJobStatus` (7.6 KB) were not decoded.
