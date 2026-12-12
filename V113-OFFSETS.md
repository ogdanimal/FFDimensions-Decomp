# 1.1.3 GameClass offsets (semantic checks, dynarmic prototype, 1.1.3 alone)

Method: `tools/v113/route.sh` (fixed clock, 1 frame = 1/60 s), `--gcdump N:file` (0x80000 bytes of GameClass) at known frames, plus `--shot` PNGs.
Dumps cited are in `build/v113-probe/w/` (A* = route run, frame in the name; B* = first random battle, run 2) and `build/v113-probe/dumps/`. Screenshots: `w/keep/s16300.png` (before the hit) and `s16900.png` (results screen).
Frames: A10300/A10360/A10900 field; A12700 world idle; A16700 and B16300/B16500/B16900 battle. In the battle Sol was hit by the Nutkin between f16420 and f16500 (71 -> 62 on screen); the party won by ~f16900.
Offsets of unchanged B45 guesses are those in `v113-hookmap.tsv`.

| name | 1.2.0 off | B45 guess | 1.1.3 off | verdict | evidence |
|---|---|---|---|---|---|
| mode word (3 field+world, 4 battle) | 0x175f8 | 0x166dc | 0x166dc | VERIFIED (STRONG) | gcmulti STRONG over 10 pairs; this run 3 at f10300..14100, 4 at f16700 |
| mode block 0x166e0 / 0x166e4 | 0x175fc / 0x17600 | - | 0x166e0 / 0x166e4 | likely | 0x166dc 3,3,3,3,3,3,3,4; 0x166e0 mirror 4,...,3; 0x166e4 equals 0x166dc (field f10300 -> battle f16700) |
| MenuClass base | 0x34460 | 0x3204c | 0x3204c | VERIFIED (STRONG) | 65792 in field/world/battle, 257 in one other scene; CONFIRM in all 10 pairs |
| play time (ms, saved) | 0x1a130 | none | 0x191b8 | likely | int32 ms: 132800 (f10300), 133800 (f10360, +1000 per 60 frames), 142800 (f10900, +10000 per 600), 172800 (f12700), 173800, 182800, 196134 (f14100), 239467 (f16700); battle run 232800..242800, +1000 per 60 frames; never resets across field/world/battle. Counts milliseconds (the 1.2.0 log also says ms), not seconds. 0x1a130 - 0xf78. Missing: the game's own play-time display / a save-slot cross-check |
| app clock (ms, not play time) | - | - | 0x16638 | unknown | also +1000 per 60 frames (1171666 at f10300, 1278333 at f16700), constant 1038866 above 0x191b8; 0x1665c/0x16660 = the same in seconds (1171, 1172, 1181...) |
| frame counter | 0x17540 | 0x16640 | 0x16640 | VERIFIED as counter (not play time) | 5144 -> 5174 (+30 per 60 frames) -> 5444 (+300 per 600) -> 6344 (f12700) -> 8344 (f16700): exactly 0.5 per frame, a 30 Hz tick; no reset on map change or battle start. 0x16668 is the same counter minus 41 |
| state word | 0x17554 | 0x16654 | 0x16654 | REFUTED as counter | 4 (field), 4 (help), 1 from f13300 (world), 1 in battle: a small state, not time/frames; meaning unknown |
| scenario | 0x19fe0 | 0x190c0 | 0x190c0 | unknown | 0 in every dump of this route (no scenario change seen) |
| party HP block | 0x21400..0x21410 | 0x20478..0x20488 | 0x20478..0x20488 | REFUTED as current HP; likely max HP, max MP, stats of one character | field 71,21,12,12,11 = Sol (max HP 71, MP 21 on screen); in battle 81,16,13,10,12 = Glaive (max HP 81, MP 16). All five ints stay identical through the hit (Sol 71 -> 62) and the whole battle (B16300..B16900), so never current HP; which character it shows changes between field and battle |
| battle actor record (Sol) | - | - | 0x406c0 max HP, 0x406c4 current HP, 0x406c8 max MP, 0x406cc current MP, 0x406d0 / 0x406d4 stats | VERIFIED (current HP, Sol) | 0x406c4: 71 at f16300, 62 at f16500..16900; screen 71/71 then 62/71. It is the only int in the dump that went 71 -> 62. 0x406d0=12, 0x406d4=11 equal the field block's stats. Diana and Glaive took no damage, their records not located |
| map id | FieldClass+0xdc10 (0x350d0+0xdc10) | none | 0x3f2ec | VERIFIED | 300 at f10300 and f11000 (field), 301 at the help screen f12580, 1 on the world map f12700..f14100 and 1 in battle f16270..f16900 (battle keeps the map id). 1.1.3's first field is 300 then 301; 1.2.0 log showed 301 then 1, same ending |
| map-id neighbour | - | - | 0x3f2fc | unknown | 0 in the first field, 1 from help f12580 on (world, battle) |
| constant 301 | - | - | 0x7e3f4 | unknown | 301 in every dump including world and battle: not the live map id |
| layout table | 0x172f8 | 0x164dc | 0x164dc | likely | PTR-OK (holds a guest address) in all pairs |
| 0x488a4 | - | - | 0x488a4 | likely | PTR-OK (earlier probe) |
| 0x3204c block (discover.txt) | 0x34460 .. 0x35060 | - | 0x3204c, 0x32050, 0x32078/7c, 0x32840/44, 0x3285c..0x32884, 0x32ba0..0x32bb8 | likely | value series match 1.2.0 across scenes (65792/257; 354,390,...; 31,377,26,24,308; 65536) |
| other discover.txt rows | 0x12c, 0x3ae8/ec, 0x38fe0/4, 0x35db4, 0x44f68 | - | 0xb4/d4/11c, 0x392c, 0x36a58/5c, 0x33848, 0x42c60 | likely | same series as 1.2.0 across scenes (e.g. 0x42c60: 0 field/world, 11 battle); small values, weak |

## Save format 1.1.3 vs 1.2.0 (worker M, 12-09)

**Verdict: the formats match; a 1.2.0 `save.bin` loads in 1.1.3 unchanged.** Static comparison of both libs' save code (1.1.3 decompiled with Ghidra, literal-pool constants read from the lib), then run: 1.1.3 loaded `build/fixtures/save-filled/save.bin` (File1, map 500) through Load Game into the field, and its suspend slot from `rnd2004` through Resume ("Load complete", map 2004, scenario 5). Run folders and scripts: `build/v113-probe/save/` (`run.sh` = 1.1.3 with a fixture, `run120.sh` = 1.2.0, `all2.sh` = gcmulti with the two new pairs).

Static (all V):
- Container identical: `save.bin` 260,000, slot 0x3b5c at 0x80, suspend 0x5a9d at 0x37ae4, system block, `ffl.bin` 256 bytes. Checks identical: status 3, checksum at +0x3b5b = low byte of 3 + sum of bytes 1..0x3b5a. The suspend tail checksum at 0x5a9c (sum of bytes 1..0x5a9b) is written the same way. Save/Load/Suspend call the same functions with the same constants.
- `SetGameData` / `GetGameData`: every slot offset and size is identical, field for field. That includes 0x13/0x14 scenario, 0x19..0x1f options, the three item banks (0x21 + 0x2a1, stride 0x780), party 0x16a1/0x16a2, blocks 0x16c0..0x1758, member records 0x1761 (209 bytes, 24 of them), map-name 0x2af9, map id 0x2bfa, 0x2c0a..0x2c22, event flags 0x2c2a, 0x3ad4..0x3adf. The `GetGameData` quirk (map-name word read from 0x2afb, not the 0x2af9 that is written) is in both. The in-memory `MEMBER_STATUS` offsets used by `SetMemberData` / `ReadMemberData` are the same too. `FieldClass::SaveData` has the same shape (4 flag types, 3 variable types, banked groups x6, final byte + word); not compared table by table, but the next field lands at 0x3ad4 in both, so the span is equal.
- **The only differences (all harmless for loading):** (1) 1.2.0 writes a UTC timestamp (year-1900, month, day, hour, min, sec) at slot+0x3ae0..0x3ae5; 1.1.3 never writes or reads it (its bytes stay 0, are not read, and the checksum covers them either way). (2) 1.1.3 keeps play time as an int64 in two words (low at 0x191b8, high at 0x191bc); 1.2.0 as a 64-bit value; both store ms / 1000 as BE32 at slot+3. (3) Only the GameClass/App source offsets move (table below).
- 1.1.3's `GetGameData` also runs a few debug `sprintf`s at the end; no effect.

Slot field source offsets, 1.2.0 -> 1.1.3 (from the Set/GetGameData pairs; GameClass `this`, or the App struct for the rows marked A, both inside the 0x80000 gcdump window):

| field | 1.2.0 | 1.1.3 |
|---|---|---|
| play time ms (int64) | 0x1a130 | 0x191b8 |
| counters x3 (first = gil of the slot summary, 20000 in the fixture) | 0x21488/8c/90 | 0x20500/04/08 |
| scenario / max scenario | 0x19fe0 / 0x19fe4 | 0x190c0 / 0x190c4 |
| flags word / bit sets | 0x1a170, 0x1a178, 0x1a174 | 0x191f8, 0x19200, 0x191fc |
| option bytes x5 | 0x1a14c..0x1a15c | 0x191d4..0x191e4 |
| BGM / SE / 3rd / fix-screen / 5th (applied when slot+0x3ada == 1) | 0x1a138 / 3c / 40 / 48 / 44 (A) | 0x191c0 / c4 / c8 / d0 / cc (A) |
| item bank select; bank byte arrays base; bank BE16 arrays base | 0x21730; 0x21734 (+0xa00, +0x1400); 0x23534 | 0x207a8; 0x207ac; 0x225ac (stride 0xa00 each) |
| bank pointers | 0x25338 / 0x25340 | 0x243ac / 0x243b0 |
| party index; party lists (3 x 8 ints, stride 0x20) | 0x21424; 0x21428 | 0x2049c; 0x204a0 |
| 3 x 32-byte blocks; 3 x 16-byte blocks | 0x21494; 0x214f4 | 0x2050c; 0x2056c |
| bytes at slot 0x16c0..0x16c2; 0x1758..0x175a | 0x2172c..2e; 0x21524..26 | 0x207a4..a6; 0x2059c..9e |
| member records (24 x 0x4c4) | 0x1a180 | 0x19208 |
| 0x3ad4 word; 0x3ad6/7/8 | 0x25348; 0x25354/4c/50 | 0x243b4; 0x243c0/b8/bc |
| App: map id (BE16 at slot 0x2bfa) | 0x42ce0 (FieldClass 0x350d0 + 0xdc10) | **0x3eb08** (FieldClass base 0x32c08) |
| App: map-name word; 0x2c0a/12/1a/22 bytes; 0x3ad9 byte | 0x35684; 0x35d40/44/48/50; 0x35ba0 | 0x33174; 0x337d4/d8/dc/e4; 0x33644 |
| App: slot bytes 0x1e / 0x1f | 0x42d28 / 0x35bb8 | 0x3eb48 / 0x3365c |

Runtime checks (1.1.3 loaded from the fixture; 1.2.0 loaded from the same save to the same field, dumps `q2/f2900.bin`, `r3/f5500.bin`): member names Sol / Aigis / Dusk at 0x19208 + n*0x4c4 equal 1.2.0 at 0x1a180; party index 0 and list 1,2,5,-1.. equal; level byte (rec+0x34) 1 and exp (rec+0x38) 103 equal; map name word 340 and map id 500 equal; item bank select 0; BGM/SE 100 equal; gil 20000 at 0x20500.

### Play time 0x191b8 (the coordinator's check): VERIFIED
Load screen shows File1 "Time 0:03"; slot+3 is BE32 212 (s). Right after the load 0x191b8 holds 212000 plus elapsed time: 231400 at f5500, 241400 at f6100 (+10000 per 600 frames, ms). Suspend load: slot time 186 s -> 0x191b8 = 186000 at the first frame after Resume completed. So 0x191b8 is play time in ms (int64 with 0x191bc), confirmed by the code (SetGameData stores it / 1000, GetGameData multiplies by 1000) and by value. Verdict for the "play time" row: VERIFIED (was likely).

### New or changed rows
| name | 1.2.0 | 1.1.3 | verdict |
|---|---|---|---|
| map id (saved, drives load) | App+0x42ce0 | **0x3eb08** | VERIFIED: 300 / 301 / 1 along the new-game route, 500 after loading the fixture, 2004 after Resume. 0x3f2ec (earlier "map id") stayed 0 after a slot load: it is a second copy set elsewhere, so use 0x3eb08 |
| scenario | 0x19fe0 | 0x190c0 | VERIFIED: 5 after Resume of rnd2004 (slot byte 0x13 = 5) |
| scenario var5[3] (FieldClass+0xe464) | 0x43534 | 0x3ef54 | VERIFIED 12-09 (late save, value 5; see "Distinctive late save") |
| the table above | | | static VERIFIED, party/names/exp/map/gil/volume checked at runtime |

gcmulti with the pair (1.2.0, 1.1.3) at the same loaded field added twice (`save/a` f2900/f5500, `save/b` f3500/f6100) to the existing 10 pairs: before 2 STRONG / 34 OK / 50 NONE; after **3 STRONG, 33 OK, 36 NONE, 14 CONFLICT** (86 rows, 12 pairs). New STRONG: 0x17634 -> 0x16710 (values 11 / 3, a mode-like pair). 0x34460 -> 0x3204c is CONFIRM in all 10 old pairs and `=` (value 0 in the save pair) in the new ones. AMBIG rows did not become CONFIRM/MOVE/NOFIND in the new pairs (per pair: 1 CONFIRM, 2 PTR-OK, 74 AMBIG of which 47 equal, 7 NOFIND). The 14 CONFLICTs are rows that are 0 in both versions in the save scene but 1.0f / 8448 in the new-game route (renderer/camera state not set up in a save start), not evidence against the offsets. A loaded save gives more equal zeros, not more proof: the useful result of this task is the exact Set/GetGameData offset table above, which replaces guessing for the saved fields.

## Distinctive "late" save: second comparison round (worker M, 12-09)

Goal: make GameClass values distinctive (not 0/1/-1) so AMBIG rows can become CONFIRM or MOVE. Files in `build/v113-probe/late/` (untracked): `mk.sh` (recipe), `rt.sh` / `run2.sh` / `pair.sh` (drivers), `d120-{A..E}.bin` / `d113-{A..E}.bin` (the 5 dump pairs), `all3.sh` (old 12 pairs + these 5), `new.sh` (new pairs alone), `old.txt` / `new.txt` / `all3.txt` (gcmulti -v output). Run under bash.

### Recipe (no save contents here)
1. Base: fixture `build/fixtures/rnd2004/save.bin` (suspend slot, map 2004, scenario 5). `mk.sh` runs `saveedit.py set --slot 15`: gil 123457; items Potion x37, Hi-Potion x23, Ether x11, Phoenix Down x7, Antidote x13, Tent x9, Knife x3; exp Sol 1555 / Aigis 3900 / Dusk 2701 / Sarah 1333 / Nacht 777 / Alba 5003 (levels 10/13/11/9/7/14); HP 137/211/173/97/163/119 and MP 33/47/39/27/51/29; JP Sol 211, Aigis 157; party 0 = Sol,Aigis,ids 1,2,5,3 = Sol, Aigis, Alba, Sarah; flags 2:0:50, 2:0:53, 1:0:77, 1:0:130, 1:0:201, 3:0:20 = 1; vars 3:0:12=77, 3:0:13=-19, 3:0:14=1234, 1:0:30=57, 4:0:7=33. Do NOT use `--set-member M.0x40:2=...`: 0x40 is equipment (it broke Sol's gear; removed). Clearing flags 2:0:40/41 (the GOTO_RANDOM arrival event) is needed so the field stays idle; the game writes them back, harmless. Scenario stays 5.
2. 1.2.0 headless (`rt.sh`, run from a scratch dir, `--save edit.bin`), Resume taps from the README (`--tap 700:640:400 820:1015:398 880:1015:398 1000:1096:347 1080:640:360`), then the field Menu (tap 1140:48) opened and closed (Back 1100:676), then the game's own save scene: `--field-mode 1300:0x30005` (the Save list: the field menu's Save cell is greyed in this dungeon; the field-mode shortcut opens the same `SaveSceneExec`), tap File1 (600:210) -> "Save complete." The game wrote slot 0 (play time 197 s). `saveedit dump --slot 0 --flags` shows every value above (Nacht's HP was clamped by the game to 118/34 MP; flags 2:0:40/41 reappeared).
3. Both versions loaded that `save.bin` through **Load Game** (`pair.sh`): taps `700:640:400`, `820:1010:453`, `880:1010:453` (Load Game row, two taps), `1050:600:210` (File1), `1200:1096:347` (Yes), `1280:640:360` (close "Load complete"). 1.1.3 = `build/v113-hook/ffd113-proto` with `FFD113_FIXED_CLOCK=1 FFD_NO_PACE=1`, same arguments. Same field (map 2004) in both; screenshots of menu and battle look identical. Dumps (`--gcdump`): A f1700 field idle; B f2000 field menu open (tap 1140:48 at 1850); C f2400 after menu closed + `--key 2200:down:20`; D f2600 and E f2650 in the battle (`--battle 2500:1`; mode word 4 in both; the battle with this party ends by f2680, so dump inside it). Mode word 3,3,3,4,4 in both.

### gcmulti results (86 TSV rows)
Per pair, new pairs (CONFIRM / PTR-OK / AMBIG (of which equal) / MOVE / NOFIND): late/a 3 / 2 / 73 (46) / 0 / 6; late/b 4 / 2 / 72 (45) / 0 / 6; late/c 4 / 2 / 75 (40) / 0 / 3; latebtl/a 5 / 2 / 74 (39) / 0 / 3; latebtl/b 5 / 2 / 74 (39) / 0 / 3. Old pairs had 1 CONFIRM, 2 PTR-OK, 74-78 AMBIG, 0 MOVE, 3-7 NOFIND each. New pairs alone: 6 STRONG, 40 OK, 5 CONFLICT, 35 NONE; old + new (17 pairs): 4 STRONG, 32 OK, 15 CONFLICT, 35 NONE (was 3 / 33 / 14 / 36 for the 12 old pairs).

**Moves: 0.** No row moved from AMBIG to MOVE. One real AMBIG -> CONFIRM, two counters:
| 1.2.0 | 1.1.3 | value | name | verdict |
|---|---|---|---|---|
| 0x43534 | **0x3ef54** | 5 (all 5 pairs; 0 in all scenario-0 states, old dumps) | scenario index, var5[3] (FieldClass 0x350d0 + 0xe464; 1.1.3: FieldClass 0x32c08 + 0xc34c) | **VERIFIED (was OK)**: equals scenario 5 in the 5 late pairs and 0 in the scenario-0 old pairs; unique int == 5 within +-0x100 of it; the other scenario copy 0x190c0 (verified) also 5 |
| 0x17540 | 0x16640 | 844..5469 | frame/tick counter | counts equal in the late pairs only because the two runs share the same timeline; in the old pairs (different boot lengths) it differs: do not use as evidence (gcmulti prints CONFLICT) |
| 0x44d80 | 0x40518 | 0 / 5 / 30 in late pairs | MenuClass-ish counter | also a counter (518 vs 511 in the field, 241 vs 217 in old battles): not evidence, stays CONFLICT |
0x17634 -> 0x16710 (value 11) now C in 7 pairs, 0x34460 -> 0x3204c unchanged. The new CONFLICTs are the same 14 zero-vs-1.0f rows as before plus 0x17540 above; no earlier verified offset (0x3eb08 map id, 0x190c0, 0x191b8, 0x166dc, 0x16710, 0x32c08) is contradicted.

Why so few: almost every remaining AMBIG row is a camera / renderer / view-mode constant (0, 1.0f = 0x3f800000, 8448), not something a save changes. A distinctive save makes only saved state distinctive; the Set/GetGameData table above already covers that, and the late dumps confirm it again with new values at the 1.1.3 offsets: gil 123457 at 0x20500 (1.2.0 0x21488), exp 1555/3900/2701/1333/777/5003 at rec+0x38 (0x19208 + n*0x4c4 vs 0x1a180), the equipment words at rec+0x3c..0x48, scenario 5 at 0x190c0, party list 1,2,5,3 at 0x204a0 (1.2.0 0x21428). Extra copies of the gil (menu display): 0x48a9c / 0x48cf4 in 1.1.3 = 0x4e10c / 0x4e364 in 1.2.0, the same -0x5670 delta as the verified row 0x4e0ec -> 0x48a7c.
