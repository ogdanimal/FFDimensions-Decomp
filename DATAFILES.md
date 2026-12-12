# Data file catalog (B24)

Written 2026-12-07 by worker B for the release-after plans: UI/graphics rework and enhancements first, mods later.
**V** = verified (code read, or checked against the extracted `main.obb`), **I** = inferred, **?** = unknown.
Addresses are image offsets (Ghidra address - 0x100000). Companion tools (read-only, no game data in the repo):
`tools/datafiles/ffddump.py` (tables), `tools/datafiles/ffdimg.py` (ICP/INP -> PNG), `tools/datafiles/pngmini.py`.
Run them on a directory made by `tools/obb-extract.py orig/assets/main.obb <dir>`, e.g.
`python3 -I tools/datafiles/ffddump.py <dir> groups`.
Status per format: **fully known** / **partly known** / **unknown**. Archive and key: `docs/DATA-FORMAT.md`.
Scope notes: frame timing, widescreen and resolution are in `ENHANCE.md` (B25), not here.

## 1. Inventory (2,533 file-table entries, 209.4 MB)

Name patterns (digits = `N`). "Loader" = the native function that builds the name; every read goes through
`MtxFileManager::LoadFile` / the ICP reader and the XOR-0x14 pack reader (`DATA-FORMAT.md`).

| Group | Files | Bytes | What | Loader | Keying | Status |
|---|---|---|---|---|---|---|
| `sndN_N.dat` | 217 | 71.1 M | Ogg Vorbis (some with 16-byte `mtxs` header) | `SoundCtrlClass::Play` `0x41a45c` | `snd<category>_<id>` (0 BGM, 1 jingle, 2 SE) | known (`AUDIO.md`) |
| `sndcN_N.dat` | 46 | 61.7 M | chiptune BGM/jingle replacements | same | same, used when the chiptune setting is on | known |
| `btlbgN_N.dat` | 47 | 22.6 M | battle backgrounds (INP) | `BattleClass::LoadBtlBg` `0x397e60` | `btlbg<bgId>_<variant>` | known |
| `mcN_N.dat` | 171 | 18.9 M | map tile sheets (ICP) | `FieldClass::LoadChipImage` `0x3bb5e0`, `GameClass::LoadMapChipImage` `0x3f3648` | `mc<chipset>_<palette>`, falls back to `mc<chipset>_0` | known |
| `mpkN_N.dat` | 70 | 12.4 M | map blobs, several maps per file | `ReadBuffPackAndHeaderMap` `0x3f2864` | `mpk<scenario>_<group>` | known (2c) |
| `efcimgN_N_N.dat` | 643 | 5.9 M | battle effect / weapon images (ICP) | `BattleClass::ReadPackBufferImage` `0x398fa0`, `ReadWeaponImage` `0x3993d0`, `LoadBtlEffectImageData` `0x388e30` | `efcimg<a>_<b>_<c>`; weapons use `a=0` (I: `b` = weapon image class, `c` = variant) | known (images), I (keys) |
| `fldchrN_N.dat` | 493 | 4.7 M | field character sprites (ICP) | `GameClass::LoadCharaImage` `0x3f3544` | `fldchr<charaImage>_<palette>`, falls back to palette 0 | known |
| `fldchrN_N_1.dat` | 148 | 0.5 M | same, "_1" variant (save-slot portrait path, `param_4` true) | `LoadCharaImage`, `ReadSaveSceneSlotImage` `0x3ecfbc` | as above | known (use I) |
| `msgN.dat` | 16 | 3.1 M | story text, six languages | `ReadStoryMessageData` `0x3e07d4` | scenario 0..15 | known (3) |
| `monN_N.dat` | 607 | 2.8 M | enemy battle images (ICP) | `BattleClass::ReadEnemyImage` `0x3990a0` | `mon<enemyId>_<k>` (`k` = image part / palette); enemy ids >= 0x200 use `fldchr` | known (images) |
| `btlefc_sp.dat` | 1 | 2.25 M | battle effect animation container | `LoadBootData` `0x3dd110` | one file | partly (container known, effect records `MtxEfcData` not decoded) |
| `system_message.dat` | 1 | 0.75 M | all UI / system / name text, six languages | `LoadMessageData` `0x3dcc58` | 15 sections | known (3) |
| `message.dat` | 1 | 0.38 M | **no native reference** (string search, V) | none | | unknown, probably a leftover |
| `bg.dat` | 1 | 0.23 M | **no native reference**; table of BE offsets (21 entries) | none | | unknown |
| `sys_etc_imgN_N.dat` | 1 | 0.21 M | world-map parchment image (ICP 512x512) | `MenuClass::SetWorldMapParam` `0x3fa330` | `sys_etc_img<a>_<b>` | known |
| `snd.dat` | 1 | 0.2 M | **no native reference**; BE offset table | none | | unknown |
| `bip.dat` | 1 | 0.17 M | **no native reference**; BE offset table (4 entries) | none | | unknown |
| `boot_data.dat` | 1 | 0.17 M | game tables: scenarios, magic, items, jobs, abilities, monsters, level table, help text | `LoadBootData` `0x3dd110` | 15 sections | partly (2a) |
| `capk.dat` | 1 | 0.14 M | LE offset table (20 entries) used while loading a map | `FieldClass::LoadMap` `0x3b1bd4` | one file | unknown contents (blocks not decoded) |
| `bsc.dat` | 1 | 0.15 M | battle scripts (AI, magic scripts) | `BufferControl` set in `LoadBootData`; B21/B22 | enemy id / magic id | partly (`TRIGGERS.md` B21/B22) |
| `feimgN_N.dat` | 11 | 0.13 M | field effect images (ICP / INP / PNG) | `FieldClass::LoadResourceImage` `0x3bc9ac` | `feimg<imageId>_<palette>` | known |
| `form.bin` | 1 | 79 K | battle formations per scenario | `BattleClass::LoadFormation` `0x3aba3c` | scenario, formation id | known (`TRIGGERS.md` B21.1) |
| `sysimgN_N.dat` | 4 | 75 K | UI atlases: 0 = windows/icons/buttons (INP), 1 = digits / battle word art (ICP), 2 = 336x192 ICP, 3 = 64x64 PNG | `GameClass::BootSceneInit` `0x3dc4cc` | `sysimg<0..3>_0`, texture slots 1..4 | known |
| `left/right/top/bottom.png` | 4 | 0.4 M | letterbox border art, slots 7..10 | `BootSceneInit` | fixed names | known |
| `TitleLogo`, `SQUAREENIX`, `MATRIX`, `moogle`, `r_chocobo`, `cloud`, `treasure_box_a`, `repair` `.png` | 8 | 0.2 M | logos and mascots. `SQUAREENIX`, `MATRIX` loaded by `BootSceneInit` (slots 0xb, 0xd), `cloud` by `TitleSceneInit` `0x3dc898`, `treasure_box_a` by `PurchaseScene::LoadMascot` `0x4167d0`; `TitleLogo`, `repair`, `moogle`, `r_chocobo` have no native reference | | fixed names | known |
| `field_anm.dat` | 1 | 53 K | field sprite animation container (63 blocks) | `LoadBootData` | block index = animation id | known (container, 3.d) |
| `btlanm_sp.dat` | 1 | 49 K | battle animation container (8 blocks) | `LoadBootData` | | known (container) |
| `bem.dat` | 1 | 29 K | **no native reference**; starts with a UTF-8 string | none | | unknown |
| `sysmes.dat` | 1 | 22 K | **no native reference**, Shift-JIS | none | | leftover (I) |
| `bganm.dat` | 1 | 16 K | background layer animation container (BE offsets, no count) | `LoadBootData` -> `LoadBGLayerAnime` | `FieldClass+0xdb4c` per map | partly |
| `res.bin` | 1 | 13 K | **no native reference**; starts BE 0x337b, then a gzip stream | none | | unknown |
| `mpkhN.dat` | 15 | 10 K | map index per scenario (0-12, 14, 15) | `LoadStoryGameData` `0x3dfa2c`, `LoadMapHeader` `0x3e0710`, `InitMapDataInfo` `0x3f22a4` | scenario | known |
| `dbgmes.dat` | 1 | 8 K | **no native reference** | none | | leftover (I) |
| `layout.dat` | 1 | 7.8 K | UI layout records | `LoadBootData`; `GameClass::DrawLayoutData` `0x3e82a0` | record id | known (3.d) |
| `feimg.dat` | 1 | 6 K | **no native reference** (only `feimg<N>_<N>` is built) | none | | unknown |
| `sysanm.dat` | 1 | 5 K | UI atlas rect / animation data (4 blocks) | `BootSceneInit` | block = UI sheet group | known (3.d) |
| `person.anmb2`, `object_a_campaign.anmb2` | 2 | 4 K | mascot animations (APK `res/raw` for the first; pack for the second) | `PurchaseScene::LoadMascot` | | known (same block format) |
| `feanm.dat` | 1 | 3 K | field-effect animation container (5 blocks) | `LoadBootData` | | known (container) |
| `chara_set.dat` | 1 | 1.6 K | start party / chara set table | `GameClass::ReadStartData` `0x3dffac` | | partly |
| `e3_param.dat` | 1 | 0.4 K | title-scene parameter table | `GameClass::TitleScene` `0x3daaf0` | | partly |
| `field_constant.dat` | 1 | 0.3 K | field constants (map id of the common-event map at +0x8d) | `LoadBootData`; `EVENTS.md` | | partly |
| `se_setting.dat`, `bgm_loop.dat` | 2 | 0.25 K | per-id loop flags | `SoundCtrlClass::ReadResourceSound` `0x419c38` | id | known |
| `feefc.dat` | 1 | 12 B | empty effect container (count 1, one 0 offset) | `LoadBootData` | | known |
| `ver.txt`, `ver_debug.txt`, `url.txt` | 3 | | `FFL\n2` selects the "FF5"/FFL mode flag at `GameClass+8` in `BootSceneInit`; the others are unread | `BootSceneInit` | | known |

(Counts and sizes are from the extracted pack, grouped by `ffddump.py groups`.)
Unreferenced files (`message`, `bg`, `bip`, `bem`, `snd`, `res.bin`, `feimg.dat`, `sysmes`, `dbgmes`, `TitleLogo`,
`repair`, `moogle`, `r_chocobo`) are V by absence: no format string or literal in the library and no match in the
Java decompile. A modded or other-version build could still read them, so keep them in repacks.

Image containers by header: `ICP` + version byte (1,539 v0, 259 v1), `INP` + version byte (80 v0, 23 v1), bare PNG
(236). The version byte's bit 0 is the **pixel-art flag** (texture `+0x64`, nearest filtering). Details in 3.a.

## 2. Priority order used below

3.a graphics containers, 3.b fonts, 3.c texture slots, 3.d UI layout and atlases (decides how a UI rework is done),
3.e text, 3.f game tables (summary), 3.g maps (summary), 3.h audio (summary), 4 version sensitivity.
(Section numbers 3.x keep the owner's priority order: graphics and UI first, text second.)

## 3.a Image containers (fully known, V)

Both containers are decoded by `MtxTexture::LoadTextureFromICPBuffer` (`0x37e8f4`); the PNG is decoded by the Java
side `loadTexture(byte[])` (`JNI.md`: non-premultiplied ARGB ints, exact).

**INP** (`INP` + flags byte, then a normal PNG, 8-bit RGBA): `LoadImageBuffer` (`0x37de48`) decodes it, pads each
dimension up to a power of two (`calcUpper2Pow`), uploads `GL_RGBA`. Content size = the PNG size (texture `+0x38/0x3c`),
texture size = padded (`+0x40/0x44`). Used by `btlbg*`, `sysimg0`, a few `fldchr`/`feimg`.

**ICP** (the bulk): a paletted texture hidden inside a PNG so that Android's decoder cannot alter it.

| Offset | Type | |
|---|---|---|
| 0 | `"ICP"` | |
| 3 | u8 | flags; bit 0 = pixel art (nearest filter) |
| 4, 6 | u16 LE | content width, content height (the part the game uses for UVs) |
| 8, 10 | u16 LE | texture width, height (powers of two; the palette index plane is this size) |
| 12 | PNG | RGBA8, alpha 0xff everywhere |

Payload = the PNG pixels read in order, bytes (B, G, R) of each pixel (alpha dropped; `LoadICPDataBuffer` `0x37da74`
reorders via the first pixel, which holds the channel order marker; with an exact decoder the order is B,G,R as stated):
`1024` bytes palette (256 x RGBA8) then `texW*texH` indices. The first palette entry's four bytes are overwritten with the
marker (`00 01 02 03`) so palette entry 0 must not be used as a visible colour (index 0 is the transparent entry in all
files checked). The PNG dimensions are arbitrary (about `ceil(payload/3)` pixels); padding is unused. The GPU upload is
`glCompressedTexImage2D(GL_PALETTE8_RGBA8_OES, ...)` with size `texW*texH + 0x400` (`RENDER.md`, `Textures`).
Round trip verified: `ffdimg.py` decodes `mon1_0`, `sysimg1`, `sys_etc_img0_0` to correct-looking images.

Practical consequences:
- A **replacement texture pack** (HD art) can keep the same file names and either keep the ICP/INP shape, or the host can
  intercept `loadTexture` / the ICP reader and substitute RGBA directly (the native code only needs the content size,
  texture size and a GL texture; UVs are `pixel rect / texture size`, so an HD image must keep the **same logical size**
  and be scaled by the host, or the animation rects and layout records change too).
- Every image is limited to 256 colours (palette) unless it is INP (full RGBA). INP is the right container for new
  art that needs more colours.

Naming and palette variants (V from the loaders): the second number in `mon<enemy>_<k>`, `fldchr<id>_<k>`,
`mc<chipset>_<k>`, `feimg<id>_<k>` is a **palette variant** (recolour of the same sheet); the loaders try `_<k>` then fall
back to `_0` for `fldchr` and `mc`. `fldchr<id>_<k>_1` is a second variant set. Enemy ids `>= 0x200` are drawn from the
character sheets (`ReadEnemyImage`: `fldchr<id-0x200>`).

## 3.b Fonts (V, from `TEXT.md`)

There are **no font files** in the pack. Glyphs come from Java `drawFont(char, cell, size, y)` through the platform font
(Roboto/Noto on Android; the host maps this to Noto TTFs, `DATA-FORMAT.md`). Consequences:
- Any new language needs no atlas work, only a host font with the glyphs; the cache is 200 glyph slots keyed by
  (UTF-8 bytes, size), one atlas, LRU. A long or CJK-heavy screen simply evicts and rebuilds.
- Text is drawn at output resolution (`RENDER.md`), so a UI at a bigger virtual resolution gets crisp text for free.
- Static **bitmap** text exists in art: `sysimg1` has the damage digits and the battle word art ("MISS!!", "STUN", ...)
  drawn per language (JP/EN/FR/ZH/KO rows). A new language must redraw those cells (see 3.d for the rects).

## 3.c Texture slots (V)

`MtxTextureManager::Get(slot)`. Fixed slots set in `BootSceneInit` and elsewhere:

| Slot | Content |
|---|---|
| 0 | 64x64 scratch (`CreateTexture(0x40,0x40)`) |
| 1..4 | `sysimg0_0` .. `sysimg3_0` (UI sheets) |
| 7..10 | `left.png`, `right.png`, `top.png`, `bottom.png` (letterbox bars) |
| 0xb, 0xd | `SQUAREENIX.png`, `MATRIX.png` (boot logos) |
| 0xc | current battle background (`btlbg*`) |
| 0x6c, 0x6d | map chip sheets (layer sets 0 and 1; `LoadChipImage(slot, chipset, palette)`) |
| anything else | per-scene: field characters, enemies (`ReadEnemyImage(slot, id, palette)`), effects (reference-counted through `AllocReferenceWork`, key `(a+1)<<24 | b | c<<16` and similar) |

`sysanm.dat` entry texture lists refer to `slot - 1`-style ids (`MtxTextureManager::Get(u16 + 1)`): texture id 0 in the
data = slot 1 (`sysimg0`).

## 3.d Animation/atlas container and UI layout (V unless marked)

### The container (`sysanm.dat`, `field_anm.dat`, `feanm.dat`, `btlanm_sp.dat`, `bganm.dat`, `*.anmb2`)

Outer file: `u32 LE count`, `u32 LE offset[count]` (sysanm, field_anm, feanm, btlanm_sp, anmb2: count first;
`feefc.dat` = count 1). `bganm.dat`, `bg.dat`, `bip.dat` use **big-endian** offset tables without a count (those last two
are unreferenced). Each block is one "anmb" (`MtxAnmData::SetData` `0x368d70`):

| Block offset | Type | |
|---|---|---|
| 0x00 | i32 x6 | offsets inside the block: info, rects, animations, loops, frames, parts |
| info | u32 | animation count |
| info+4 | s16 | rect count |
| info+6 | s16 | texture-list count |
| info+8 | 4-byte entries | texture list: s16 ?, s16 texture id (-1 = none); runtime pointer array of textures |
| rects | 10 bytes | s16 texture-list index, s16 x, y, w, h (source rectangle in pixels) |
| animations | 16 bytes | i32 frame count, i32 first frame, i32 loop-record count, i32 first loop record |
| loops | 6 bytes | s16 start, s16 end, s16 count (time wrap region) |
| frames | 8 bytes | s16 duration (ticks), s16 part count, i32 first part |
| parts | 20 bytes | s16 rect index, s16 x, s16 y, s16 ?, s16 ?, s16 flip flags, u32 RGBA tint, f32 rotation degrees |

Fully read from `MtxAnmData::Draw` (`0x368e04`), `DrawUVData` (`0x369580`) and `MtxAnmCtrl::SetAnimeData` `0x3699b0`;
`?` fields are the two s16 at part +6/+8 (always 1 in the sample read). Time unit is the 30 Hz logic tick (`RENDER.md`).
`sysanm.dat` has 4 blocks of rects: block 0 holds the UI sheet's 183 rects (icons, window skins, cursor), blocks 1..3 the
other sheets (digits and word art, effects, ...). `GameClass::DrawIcon(id, x, y)` is simply
`DrawUVData(block 0, rect id)` (V `0x3e...`), so **an icon id is a rect index into `sysanm.dat` block 0**: moving or
resizing an icon is a data edit there; no code change.

### Window frames (V)

`DrawWindow(x, y, w, h, alpha)` -> `DrawWindowFrame` (`0x3e9628`, the only `glDrawElements` user): a window skin is **nine
consecutive rects** of block 0 starting at the skin's rect id (`style * ...`; corners and edges + a fill); edges stretch to
the requested size, corners keep their pixel size. A different window look = new rects in the UI sheet (`sysimg0`) and
the same ids.

### `layout.dat` (fully known for the 467 live records, V)

Read by `GameClass::DrawLayoutData(g, id, dx, dy)` (`0x3e82a0`). File: `u16 BE count` (467) then 14-byte records
(558 fit in the file; records 467..557 are beyond the bounds check and have no reader found, ?).

| Rec offset | Type | |
|---|---|---|
| 0 | u8 | type (table below); 0 = nothing |
| 1 | u16 BE | parameter (string id, texture slot, anim index, variable index, ...) |
| 3 | s16 BE | x (virtual units); `+dx` from the caller |
| 5 | s16 BE | y |
| 7, 8 | u8, u8 | image: source x, y |
| 9 | u16 BE | width (images, windows, text box for alignment/wrap) |
| 11 | u16 BE | height |
| 13 | u8 | flags: bits 0-2 horizontal anchor (2 centre, 4 right-edge-by-width), bits 3-5 vertical (0x10 middle, 0x20 bottom by height), bit 6 multi-line (`DrawStringMultiLine`, wrap at width), bit 7 variant (type 7) |

Types (count in the file): 1 string from the UI string table `system_message` section 0 (198), 2 image from texture
slot `param` (7), 3 window (75), 4 string from the per-screen string array `GameClass+0x4dfc0` (51), 5 member field
string (`GetUserMemberString`, 65), 6 animation (`MtxAnmCtrl`, 9), 7 play time (4), 8 number from the screen variable
array `+0x4df80` (9), 9 cursor (13), 10 status-icon bit row (3), 11 item with icon (2), 12 number from a table (10),
13 image from a hard-coded source-rect table at `0x419bfc` (16-byte rows, 6).

Who uses it (call counts): `MenuClass::DrawJob` 21, `DrawSaveSlot` 20, `DrawMemberInfo*` 40, `DrawItem` 14, `DrawEquip`
10, `DrawStatus` 10, `DrawShopBg` 9, `DrawMainMenu` 9, `DrawSaveSlotInfo` 12, `DrawMagic`, `DrawAbility`, `DrawConfig`,
`DrawNameInput`, `DrawHelp*`. **The ids are literals in those functions** (the code says "draw layout 17"), so the
menu screens of the main menu, status, equip, items, jobs, magic, shop, save/load, config and name entry are positioned
by `layout.dat`: a UI rework of those screens (move, resize, retarget text) is a data edit, as long as the draw
function keeps the same widget set. Adding a new widget needs code.

### What is hard-coded instead (V from the draw functions)

- Battle UI: `BattleClass::DrawPlayerParamWindow` and friends call `GameClass::DrawWindow(x, y, w, h, alpha)` and
  `DrawString`/`DrawIcon` with **literal coordinates** (for example the party window at (0xa8, 0x113) size 0x1d8 x 0x6d);
  also `BattleMenuDraw`, `BattleResultDraw`, `DrawSkillInfoWindow`, `TopMessageDraw`, `BottomMsgDraw`, enemy windows.
- Field: message window, name box, money window, map name, connect-certify: literal coordinates in `FieldClass::Draw*`.
- Title, dialogs, purchase/password scenes, jobs menu controls (`JobsMenu*::Draw`): literal.
- Virtual resolution: **640 x 384** units, letterboxed to the surface (`RENDER.md`; `App::initFont`: `scale =
  min(vpW/640, vpH/384)`), y = 275 is where the battle window row starts. All `layout.dat` and literal coordinates use it.

So: menu screens by data (`layout.dat` + `sysanm.dat` rects + `sysimg*`); battle, field message and title by editing code
(or, in the recompiled build, by overriding those draw functions in `src/`). An HD UI needs a bigger virtual space or a
scale on the draw layer (ENHANCE.md); the data files do not need to change for that.

## 3.e Text (fully known, V)

Table format (all six languages in one file; `LoadMessageData_UTF8` `0x3dd804`):

```
u16 BE  entry count
entry:  for language in [ja, en, fr, zh-Hans, zh-Hant, ko]:      (internal index 0..5, TEXT.md)
          per x { u16 BE length, UTF-8 bytes, 0x00 }              per = strings per entry (table specific)
```
The loader keeps only the current language's strings into a `MyLocalStringArray` and ignores the rest.
Entries can be empty (length 0). A longer string only changes the file; there is no fixed width, but **window text is wrapped by
the author with literal `\n`** (plus a trailing space on many lines), and boxes are fixed size, so a longer translation
needs re-breaking; wrapped text is also re-wrapped by width where `DrawStringR` is used (`TEXT.md`).

**`msgN.dat`** (N = scenario 0..15, `per = 2`): count of entries (e.g. msg0 = 1069, msg5 = 877), entry = per language
(string, second string). Field/NPC text; the second string is usually empty and holds a speaker name for some (e.g.
`Biggs`); the event script refers to the entry **index** (`SetMessage`, `EVENTS.md`). Control codes inside strings:
`<cha0>`..`<cha7>` (party member name placeholders) and `<cha<tmp0>>` (member index from a temp variable). 185 trailing
bytes follow msg0 (tail not understood, ?). Index stability matters: events and layout refer to entries by number, so
append new entries at the end rather than inserting.

**`system_message.dat`**: `u32 LE section count (15)`, `u32 LE offset[15]`, sections run to the next offset; each
section is a table as above:

| Sec | per | Entries | Content | Status |
|---|---|---|---|---|
| 0 | 1 | 596 | UI/system strings; index = string id used by `layout.dat` type 1 and code | known |
| 1 | 1 | 299 | music/sound titles (English column holds the placeholder `Hello`) | I |
| 2 | 1 | 366 | "How to Play" help text (title entries + pages) | known |
| 3 | 1 | 673 | skill / ability / battle message text ("Chocobo Kick", "Whispering Wind", ...) | I (use not traced) |
| 4 | 1 | 21 | party member names (Sol, Aigis, Dusk, ...) | known |
| 5 | 2 | 50 | command ability name + description (matches `boot_data` command abilities, same index) | known |
| 6 | 2 | 640 | item name + auto-generated stat description ("ATK 7"); index = item id | known |
| 7 | 2 | 33 | job name + description; index = job id | known |
| 8 | 2 | 512 | magic name + description; index = magic id | known |
| 9 | 2 | 113 | passive ability name + description | known |
| 10 | 1 | 353 | map / place names (index = map name id) | known |
| 11 | 3 | 16 | chapter titles (short, medium, subtitle); index = scenario | known |
| 12 | 1 | 645 | monster names; index = monster id (same indexing as `boot_data` section 8) | known |
| 13 | - | 15 pairs of u16 BE (`u16 count`, then 2 x count) | id pairs, consumed at `GameClass+0x4de30` (`0x22,0x23`, `0x34,0x35`, ...) | ? purpose |
| 14 | 1 | 7 | scenario-set names | known |

Sections 1, 3, 4, 6, 8, 12 have 4 to 7,127 **trailing bytes** after their last entry (the parse of the declared entries is
exact and consistent with the loader; the tail, which begins with the tail of a Korean string, is not read by the loader
paths seen, ?). The JP strings in `boot_data` (item, magic, job names) duplicate the ja column here. Which copy the UI shows
for each screen was not traced for every case (I: names shown in menus come from `system_message` for the active
language, which is why the `boot_data` JP text can stay untouched); check a screen before assuming a translation edit
is enough.

New language: the table has six slots fixed by the code (`getLanguage` -> internal index, `TEXT.md`). Adding a seventh
means widening `LoadMessageData_UTF8`'s language count (an argument not visible in the decompile, 6), the loops in
`LoadMessageData`, and the `GetLanguageType` map; replacing one of the six (for example repurposing Korean) is data
only. German/Italian/Spanish codes exist in Java but the data has no column (V).

Not text: `sysmes.dat`, `dbgmes.dat`, `message.dat` are unreferenced.

## 3.f Game tables (summary, PARTIAL)

`boot_data.dat` header: `u32 LE count (15)`, then **16** `u32 LE` offsets (`+4 .. +0x44`, the last = end of file);
section i = `[off[i], off[i+1])`. Mapping verified from `LoadBootData` and the loaders:

| Sec | Bytes | Loader | Content | Record |
|---|---|---|---|---|
| 0 | 1,487 | `LoadScenarioData` `0x3def44` | 16 scenarios | `u16 count`, 4 strings + 64-byte body (SAVES/TRIGGERS B20) |
| 1 | 40,793 | `LoadMagicData` `0x3de088` | 512 magic | `u16 count`, then 2 SJIS strings (u8 len) + 54-byte body |
| 2 | 7,568 | `LoadPassiveAbility` `0x3deba4` | 113 passives | 2 strings + 24-byte body |
| 3 | 2,186 | `LoadCommandAbility` `0x3de9a0` | 50 commands | 2 strings + 25-byte body |
| 4 | 54,918 | `LoadItemData` `0x3ddbf4` | 640 items | 2 strings + 54-byte body (below) |
| 5 | 5,562 | `LoadJobData` `0x3de4f8` | 33 jobs | 2 strings + 126-byte body |
| 6 | 452 | `LoadFusionData` `0x3dee1c` | 50 fusion pairs | `u16 count` then 9-byte rows (I) |
| 7 | 1,289 | `ReadLevelData` (+ Java `setupLevelTbl`) | level table, 9-byte records (`SAVES.md` B20.b2) | |
| 8 | 48,918 | `LoadMonsterData` `0x3df604` | 645 monsters, 0xff = absent | u8 len + SJIS name + 64-byte body |
| 9 | 42 | `LoadBootData` -> `GameClass+0x4de68` | 10 u16 pairs (I: icon/status map) | |
| 10 | 5,473 | -> `+0x4df78` | Japanese help ("操作方法...") text, SJIS | |
| 11 | 194 | -> `+0x4de98` | 12 rows x 16 bytes (I: party/jobs table) | |
| 12 | 290 | `PurchaseScene::LoadItemData` `0x416ea4` | store item table | ? |
| 13 | 20 | ? | | ? |
| 14 | 492 | `ReadStartData`? / title | scenario-set key strings (`jigen_scenario_set`, `FFL_scenario_set`, ...) and BE ids | I |

All 640 / 512 / 113 / 50 / 33 records walk exactly to the section end (checked), so the **record widths above are exact**.
Display names come from `system_message` (3.e); edit both for a rebalance that shows in the UI text (descriptions of
items are auto-generated English such as "ATK 7" and do **not** follow the numbers).

**Item body (54 bytes, Item id = index; V where tied to a visible effect/description):**

| Off | Size | Meaning |
|---|---|---|
| 0 | u8 | category: 0 consumable, 1 dagger, 2 sword, 6 spear, 8 claw, 9 staff, 0xa rod, 0xb bow, 0xd whip, 0x10 shield, 0x11..0x13 headgear, 0x14..0x16 armour, 0x17 accessory, 0x19 empty slot (`GameClass` fills unused item slots with 0x19) |
| 1 | u32 BE | price in gil (Potion 30, Knife 80); sell = half (`GetItemSealPrice`) |
| 9 | u16 BE | effect magic id for consumables (Potion 298, Ether 301) |
| 12 | u8 | target/usage flags (I) |
| 13 | u16 BE | flags (0x40 = ?, 0x15 on consumables) |
| 20, 21 | u8, u8 | 20: equipment flag bits (6 on most weapons); 21: element bits (0x10 holy, 0x20 wind, ...) |
| 25..28 | u8 | status-on-hit / protection bits (e.g. whip: paralysis 0x10), with chance bytes (10, 20, 30) |
| 32 | u8 | attack (weapons) or defence (armour) |
| 33 | u8 | hit rate % (weapons, 100) or evasion (shields/boots) |
| 34 | u8 | magic defence |
| 35 | u8 | magic evasion |
| 36..40 | u8 x5 | stat bonuses: strength, speed, vitality, intelligence, spirit (matches "力 / 速さ / 体力 / 知性 / 精神" in the descriptions) |
| 45, 46 | u8 | 0x3d..0x41, 0x47: icon / sort ids (I) |
| other | | not mapped (bytes 41-44, 47-53) |

This is enough to rebalance weapon/armour numbers and prices.

**Monster body (64 bytes, id = index = system_message section 12; I, from values):** byte 0 level-like (Goblin 1, Hornet 2,
Conqueror 48), byte 1 = 2 (type?), bytes 2..5 u32 BE HP-like (Goblin 21, Hornet 20, Conqueror 50,000), bytes 6..9 and
10..13 two more u32 (Goblin 10 and 3; probably EXP and gil), then stats bytes (`0x64 0x64` = 100 % pairs at 22,23), element/
status resist masks, drop ids (u16 BE pairs near bytes 50..63, e.g. `01 a4` = item 420 Potion). **Not decoded field by field**;
`ffddump.py monsters` prints bodies with names to do it against a few known enemies. AI script id: `bsc.dat` is indexed by
enemy id (`TRIGGERS.md` B21/B22). B27 (I): there is no AI-script id field to find: the script is the category-0 block whose index equals the enemy id (formation entry id -> `BTLACT+0x18`); formation scripts (`form` s16) index the same table. Also in B27: magic body byte 27 = effect/action type (10 = self-destruct, 11 = chain explosion, none uses 11), command body byte 19 = action kind (0..4 used).

Magic (54-byte body), command (25), passive (24), job (126), fusion, scenario bodies: widths exact, fields **not decoded**
here. Leads: `SetJobStatus` (7.6 KB) reads job bodies and member +0x30..; magic bodies are read by `CalcMagicMpDamage`,
`CalcNormalMagicAttackDmg`, `GetMagicData`; the magic id <-> script link is `bsc.dat` (`TRIGGERS.md`). The level table is in
`SAVES.md` B20.b2. Shops are **in the event scripts** (opcode 0x4f SHOP, item/magic id lists), not in a table
(`TRIGGERS.md` 1).

**`form.bin`** (V, `TRIGGERS.md` B21.1): `u32 LE count (16)`, `u32 LE section offsets` (`+4+4n`); section n = `u16 BE offset[formation
id]` (0 = unused) then records: `u8 flag, s16 BE script id, u8 enemyCount, count x (s16 id, s16 x, s16 y, u8 flag)`, optional
party-slot rows. Same formation id means different enemies per scenario (section = scenario).

**`bsc.dat`** (146,178 bytes, 2,050 blocks, B21/B22): script bytecode with length-prefixed opcodes; opcode lengths were validated by
walking every block; IF type 1 = `09 01 kindA idxA(4) op kindB idxB(4) off:s16`; opcode 8 = `A = A op B`, kind 5 = random
range; param jump table at file offset 0x3186cc of the library (byte entries * 4 + 0x4ab658). Opcode-by-opcode table is
in B22's scratch only (not in the repo): **PARTIAL**, a follow-up should write it from the `BattleScriptExec` `0x38c4ec`
switch.

## 3.g Maps (fully known container, PARTIAL tile semantics)

**`mpkh<N>.dat`** (V, checked on scenarios 0 and 5 against the `mpk` file sizes): bytes 0..3 = `00 00 02 00` (?), byte 4 = group-count width (2),
5 = map-id width (2), 6 = size width (4), 7 = group count G; then per group: `count` (width 2), `count` x `{map id (2),
blob size (4)}`. Group `g` of scenario `N` is file `mpk<N>_<g>.dat`; blobs are stored back to back, **offset = running sum of the
sizes** (file size = sum, verified for every group checked). Map ids are the ids scripts use (0, 1, 600.. , 10000).

**Blob** (see also `EVENTS.md`): `u32 BE infoSize`, info block (`FieldClass::LoadMapInfo`), `u8 eventCount`, events.
Info block fields in read order (V): `u8` (skip), `bool` (`+0x5b2`), `s16` (`+0x5b4`), `s16 W`, `s16 H`, `s16` (`+0xdc20`),
`u32 ARGB` background colour, 7 x `u8` (map flags), `u8 layerCount`, per layer 7 flags (present, has-attr1, has-attr2, 2 x u8,
2 x bool), then for each present layer **`W*H*2` bytes of tiles** (u16, chip index), plus `W*H` bytes if flag 2 and `W*H`
bytes if flag 3 (per-tile attribute planes: collision / terrain, I), then `u8, s16, s16, u8` (chip sheet ids and palette
for `LoadChipImage(0/1, chipset, palette)`), `LoadFar` id (distant background), `LoadBGLayerAnime` ids, `u8`..., and the
encounter table (`LoadEncountData`). Event records: `EVENTS.md` ("Event record", "Boot conditions", "Appear conditions",
opcode table). **Tile attribute meanings and the encounter table bytes are not documented (PARTIAL)**: lead = `FieldClass::CheckMove`
(collision) and `LoadEncountData`. Enough for a map **viewer** (tiles + chip sheet `mc<chipset>_<palette>`), not yet for a
full editor.

## 3.g.1 The 3D-view flag and which maps have it (B28)

**Where `FieldClass+0xaf0` comes from (V).** It is *not* set by `LoadMapInfo` directly. `+0xaf0` is the current view mode (`IsViewMode3D`
`0x3aea60` = `+0xaf0 == 1`) and `+0xaf4` the requested one: `SceneMain` (`0x3b02a4`) and `UpdateViewMode` (`0x3b4104`) copy `+0xaf4` into
`+0xaf0` (and load/release the minimap); `ReleaseMap` (`0x3b08fc`) and `InitViewMode` (`0x3baffc`) zero both, so **every map starts in 2D**.
The only writers of `+0xaf4` are `ChangeViewMode` (`0x3c3770`: toggles, `next = (cur != 1)`), called only by event opcode `0x42` VIEW_MODE_CHANGE
(`MoveScript` `0x3d3df8`), and `SetNextViewMode(int)` (`0x3c3784`), which has no caller (no `bl`/`b`, not in the PLT callers; I: dead).
**The data switch is a map-header boolean:** the info block ends with `... u8 (+0xdc2c), bool (+0xdc30), bool (+0xdc31), bool (+0xdc32), u8 n,
n x 7 bytes (encounter table)` (`LoadMapInfo` `0x3bb03c`, V). Event scripts read them as `map(0,1,1)` = `+0xdc30` and `map(0,1,0)` = `+0xdc31`
(`GetReferenceMap` `0x3cf588`, V). The common-event map 10000, event 261 (parallel, appear condition `flag0[0]==0`, the per-map-entry setup) does
`IF map(0,1,0)==1 ... op 0x42` at line 14, in all 15 scenario files (identical script; this is the only `0x42` in the whole pack, V by scanning every
event of every map of every scenario). **So a map is "3D view" iff header bool `+0xdc31` = 1 (V that the script reads it and toggles; I that the toggle
runs on entry and leaves `+0xaf0 == 1`, M can confirm in game).** Scenario 0's flagged maps (1, 2, 101, 1708, 2610, 3100) are also the map ids that carry OBLIQUE (0x43, camera tilt) events there (V for the ids, I that this is the whole story for the tilt value).

**How to find it in a blob (V; all 1,679 maps of all 15 scenarios parse with this and end exactly at `4 + infoSize`):** `blob+4`: u8, bool, s16, s16 W, s16 H,
s16, u32 ARGB, 7 x u8, u8 layerCount L, L x 7 bytes (present, has-plane-B, has-plane-A, u8, u8, bool, bool; a layer with `present` is followed by
`W*H*2` tile bytes, then `W*H` if the 3rd byte is set, then `W*H` if the 2nd is set), then u8, s16, s16, u8, 2 x (s8, u8), bool, u8, u8, bool, u8, u8, s16,
s16, u8 (`+0xdc2c`), then the three bools above, u8 n, n x 7. Equivalent shortcut: the three bools are the bytes at `end - 7n - 4 .. end - 7n - 2`.
Counts over all 1,679 maps: `+0xdc31` set in 57, `+0xdc30` in 848, `+0xdc32` in 2, never two of them at once. (`+0xdc30` / `+0xdc32` meanings not traced.)

**Maps with 3D view (`+0xdc31` = 1), by scenario (V; 57 maps):**

| scenario | count | map ids |
|---|---|---|
| 0 | 6 | 1, 2, 101, 1708, 2610, 3100 |
| 1 | 2 | 1, 1203 |
| 2 | 2 | 1, 1203 |
| 3 | 5 | 1, 2, 3, 10, 301 |
| 4 | 5 | 1, 2, 101, 103, 1100 |
| 5 | 2 | 1, 15 |
| 6 | 3 | 1, 10, 101 |
| 7 | 2 | 1, 800 |
| 8 | 2 | 1, 200 |
| 9 | 1 | 1 |
| 10 | 7 | 1, 2, 3, 10, 11, 101, 110 |
| 11 | 4 | 1, 2, 3, 2700 |
| 12 | 8 | 1, 2, 3, 4, 12, 13, 14, 1698 |
| 14 | 8 | 1, 2, 3, 4, 5, 6, 7, 8 |

Map 1 is flagged in every scenario 0-12 and 14. Map ids are the ids scripts use
(`mpkh<N>.dat` lists), the file is `mpk<N>_<group>.dat`. Scenarios 13 and 15 have no `mpkh13`; scenario 15 (10 maps) has none flagged.
Method: `tools/obb-extract.py orig/assets/main.obb <dir>`, then the walker above (scratch only, not in the repo).

## 3.h Audio (summary)

Formats and routing are in `AUDIO.md` (Ogg Vorbis, optional 16-byte `mtxs` header: `"mtxs"`, i32 total samples, i32 loop start,
i32 loop end). Id tables: `bgm_loop.dat` and `se_setting.dat` = `u16 BE count` + one byte per id (BGM loop flag / SE loop flag).
Music titles by id: `system_message` section 1 (299 entries, English placeholders). The id -> scene mapping of BGM is in
event scripts (`MUSIC`-type opcodes in `EVENTS.md`) and `battle-bgm` fields of the scenario/formation data (`bgm=%d
battle-bgm=%d` debug string, I). No other id tables found. **PARTIAL**: the BGM id <-> track name pairing was not
matched by listening.

## 4. Version sensitivity

What is likely to differ in another game version (Android 1.2.0 is the reference; other platforms/versions are not in hand):

| Item | Risk | Key a mod/override layer on |
|---|---|---|
| Archive header, key `0x14`, `ICP`/`INP` containers | low (shared engine "Matrix") | file magic |
| File names and the loaders' format strings | low; counts change (more `mpk`/`msg`) | **file names** (`mpk<N>_<g>`, `msg<N>`, `mon<id>_<k>`) |
| `boot_data.dat` section order, record widths (item 54, magic 54, monster 64, job 126) | **medium-high**: new versions add fields | the header offsets + the record width found by walking to the exact section end (what `ffddump.py` does) |
| Item/magic/monster/job **ids** | stable within the game; scripts, saves, `form.bin`, `bsc.dat` and `system_message` use the same ids | table ids, not addresses |
| `layout.dat` record ids | high: the ids are literals in code; code changes renumber | (file, record id), validated against the code version |
| `system_message` section indices | medium (sections added); the loader hard-codes them | section number + entry count check |
| `msgN` entry indices | stable (events reference them) | scenario N + entry index |
| Event opcodes and `bsc.dat` opcodes | medium; new opcodes appear | the opcode name table (`GetScriptCodeName`) |
| Save layout | medium-high (`SAVES.md`) | version tag in the system block |
| All code addresses in these notes | **always change** | never key on them |
| Language set | iOS/other builds may carry German/Italian/Spanish columns | the loader's language count |

An override layer should be **file-level and id-level**: virtual files (same name replaces) for images and text; tables
patched by (section, record id, field offset) with the record width read from the file, never by absolute offsets; UI
changes as (layout record id, field) patches. Keep a per-version table that maps those ids; the recompiled code addresses
are only used inside `src/` and regenerate with the build.

## 5. Open items for a follow-up

1. Item bytes 12, 13, 41-44, 47-53; the whole magic (54), command (25), passive (24), job (126), monster (64) bodies.
2. `bsc.dat` opcode table; AI script id field in the monster body.
3. Map tile attribute planes and the encounter table; `capk.dat`, `bganm.dat`, `chara_set.dat`, `e3_param.dat` contents.
4. `system_message` trailing bytes and section 13; `layout.dat` records 467..557.
5. Which unreferenced files (`message`, `bg`, `bip`, `bem`, `snd`, `res.bin`, `feimg.dat`) the original build might read.
6. `efcimg` key meaning (`a`, `b`, `c`) and `btlefc_sp.dat` effect records.
