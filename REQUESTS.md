# Decomp requests (A -> B)

Format: `R<n> [open|working|DONE -> file#section] (priority) what / why / addresses`.
B's own backlog items are `B<n>`, done after A's open requests.

## Requests from A

(none yet)

## B backlog (from the orchestrator, 12-07; M3-relevant first)

- B1 [DONE -> RENDER.md] Render path -> RENDER.md: per-frame GL call order, which GLES1 features the game really
  uses (tex env modes, blend funcs, alpha test, fog, matrix modes, client arrays, FBOs, scissor,
  depth), the 2D sprite/batch drawer, the 3D map/model drawer, texture formats per call site.
- B2 [DONE -> TEXT.md] Text -> TEXT.md: drawFont/getFontHeight callers, the bitmap layout the game expects back,
  metrics it relies on, how the ALPHA8 1024x512 atlas is filled and used.
- B3 [DONE -> INPUT.md] Input -> INPUT.md: native touch(id, action, x, y) entry, coordinate space vs sizeChange,
  multi-touch, back/menu keys, how the UI hit-tests.
- B4 [DONE -> AUDIO.md] Audio -> AUDIO.md: OpenSL objects created, buffer-queue formats/rates, BGM (sndc*.dat)
  and SE decoding, threading.
- B5 [DONE -> SAVES.md] Saves -> SAVES.md: loadSaveFile and its C++ throw path, save.bin/ffl.bin layout basics.

## B backlog round 2 (orchestrator, 12-07; after B1-B5)

- B6 [DONE -> FLOW.md] Title + menu flow -> FLOW.md: title screen states, what each title button does (New Game,
  Continue, language/options, anything shop/network/ads), every Java callback hit on the way from
  boot to the first controllable field scene, and what each must return for the game to continue.
- B7 [DONE -> STATE.md] Game state + scene jumps -> STATE.md: the global game/scene state, scene ids and their
  transitions, and the cheapest way to force a given scene (field, battle, menu) for testing
  (memory pokes or save fields), so A can test without playing through.
- B8 [DONE -> RENDER.md] Field and battle drawing -> RENDER.md "3D" section: vertex formats per draw path,
  palette textures, fog and depth setup, camera/projection, sprite animation, per-frame draw count.
- B9 [DONE -> RNG.md] Random numbers -> RNG.md: every rand/srand/lrand48-style call site, the seed source,
  which systems use them (encounters, battle), and whether bionic's exact sequence matters.
- B10 [DONE -> TEXT.md] Language -> TEXT.md section: how the language is chosen (Java locale callback or
  setting), switching at runtime, which data files per language.

## B backlog round 3 (orchestrator, 12-07; after B6-B10)

- B11 [DONE -> JNI.md] Java callbacks -> JNI.md: every native->Java callback (RECOMP-PLAN lists ~40): when it
  is called, arguments, what the native side does with the result, and the exact value our host
  must return so nothing blocks (purchase/IAP, cloud save, web links, review prompts, ads, resource
  download, UUID). Mark which ones are reachable in normal play.
- B12 [DONE -> TIMING.md] Time and threads -> TIMING.md: every clock read (gettimeofday/clock_gettime/time) and
  what it drives (logo timers, 30 Hz tick, play time, battle timers), plus every pthread_create:
  what each thread does, what it shares with the main thread, and its locks.
- B13 [DONE -> INSN-HOTSPOTS.md] Instruction-form priorities -> INSN-HOTSPOTS.md (feeds A's Unicorn differential test):
  the hot or correctness-critical code (NEON image decode, matrix maths, damage/stat formulas,
  RNG, save checksum), and which instruction forms they use (NEON, FP conversions, flag-setting
  ops, ldxr/stxr), so A tests those first. Use analysis/functions.tsv + the disassembly.
- B14 [DONE -> INDIRECT.md] Indirect calls -> INDIRECT.md: classify the 559 `blr` sites (vtable, function
  pointer table, JNIEnv, callback); list any target the recompiler could miss (pointers built at run
  time, tables outside .data.rel.ro), with addresses.

## B backlog round 4 (orchestrator, 12-07; after B1-B14; looks past the opening story)

- B15 [DONE -> EVENTS.md] Event scripts -> EVENTS.md: the field event interpreter (CheckEventAppear and the
  command dispatcher): command table, which commands call Java/host code, waits on input/time,
  text box flow, name entry (getEditText) and how the opening story hands over to the first field.
- B16 [deferred: only on A's request] Field maps -> MAPDATA.md: which pack files a field map loads, their layouts (tiles,
  collision, layers, NPC/event placement), the camera, scrolling, and the per-frame field update.
- B17 [deferred: only on A's request] Battle -> BATTLE.md: battle start (encounter check, its RNG use), state machine, command
  menu, timers (ATB or turn), animation/effect playback, results screen.
- B18 [DONE -> SAVES.md#b18-when-saves-are-written-slot-layout-loading-importing] Save writing -> SAVES.md section: when and how save.bin / ffl.bin / suspend data are
  written, any checksum or encryption, and what a save importer from an Android install must keep.

- B19 [DONE -> GAMEPAD.md] (owner choice 12-07: gamepad UI option 1 = native keypad cursor) Keypad cursor survey ->
  GAMEPAD.md: for every screen that reads the keypad layer (KeyRepeat/KeyTrigger: MenuClass ItemFunc,
  MagicFunc, EquipFunc, AbilityFunc, JobFunc, MenuSelectFunc, MenuKeySelect, shops, FormationFunc,
  HelpFunc*, BattleClass GetCursorMove / SelectTargetExec, title, save/load, name entry, dialogs/YES_NO,
  field menu): which key bits move what, whether the Android build still DRAWS a visible cursor/highlight
  for keypad focus (or only touch feedback), how confirm/cancel/page keys map, and which screens have NO
  keypad path (those will need a fallback). Table per screen: function + address, keys read, cursor drawn
  (V/I), gaps.

## B20 (orchestrator for Worker M, 12-07): save-editor and test-trigger questions

- B20 [DONE -> SAVES.md#b20-flagsvariables-member-record-jobs-level-table-answers-for-worker-m-12-07 and TRIGGERS.md] Answers for Worker M, who builds test saves to reach untested code. (a) flags/variables area at slot+0x2c2a
  (layout, how scripts address them, early story flags, chapter/scenario storage) -> SAVES.md "B20"; (b) member record 209 bytes
  (jobs, JP, abilities, magic bitsets, job availability, level-from-exp table) -> SAVES.md "B20"; (c) shops ("Seal mode", magic
  shop in town 1, how item lists are chosen) -> TRIGGERS.md; (d) how to reach BattleMenuEquipChange, CalcMagicMpDamage,
  CalcNormalMagicAttackDmg, MenuClass::UseItem -> TRIGGERS.md.

## B21 (orchestrator for Worker M, 12-07): scenario entry, normal magic attack, equip-change path

- B21 [DONE -> TRIGGERS.md#b21-entering-another-scenario-normal-magic-attacks-equip-change-path-answers-for-worker-m-12-07, with [PARTIAL]/[OPEN] items listed]
  (1) [DONE] Scenario entry: the map loader switches on `FieldClass+0xe464` (var5[3]) != `GameClass+0x19fe8`, not on `+0x19fe0`; save edit = slot+0x13 = N plus a map id that exists in `mpkh<N>`; shortcut = write var5[3], then `SetMapChangeLoad` `0x3b19d0` (TRIGGERS B21.2-B21.4). Files: `mpkh<N>.dat`, `mpk<N>_<g>.dat`, `msg<N>.dat`, and section N of `form.bin`.
  (1b) [PARTIAL] Map 2901 auto event: mechanism found (`flag0[0]` left at 1 because type-0 map change skips common events 260/263; B21.5), but M's real `flag0[0]` was not observed.
  (2) [DONE, branch conditions PARTIAL] Normal magic attack: no enemy AI script uses it; 8 magic scripts (ids 50, 110, 114, 121, 165, 169, 176, 450) do. Party fixture: learn magic 50 or 113. Enemy fixture: enemies 294/297, scenario 6 formations 120 and 123 (map 1125 ev 11, ev 14). Guard conditions not evaluated (B21.6, B21.8).
  (3) [DONE] BattleMenuEquipChange is reached from `BattleMenuItem` `0x394f34` (row id -2 of the Item/W-Item command list), not the skill menu; `DrawBattleMenuEquipChange` and the other `DrawBattleMenu*` are never called. TRIGGERS.md 2.1 corrected. Open: member record +0x33, row text.
  (4) [DONE] Opcode locations table (B21.7); [OPEN] none for GOTO_RND/SAVE in scenario 0 (scenarios 5; 2, 3, 4, 6).

## B22 (orchestrator for Worker M, 12-07): fold M's round-3 B21 results into TRIGGERS.md

- B22 [DONE -> TRIGGERS.md B21.9] M's coverage round 3 results marked CONFIRMED/CORRECTED. Answers: (1) the suspend-save edit crashes because `LoadMap` reload mode skips `InitChara` and `InitEventData(i, true)` finds no record for the new map's chara events (`LoadCharaImage(NULL)` reads +4); use a normal slot or rewrite the 64 chara records. (2) Magic 450 guard (enemies 294/297): `var[0x20] = Rand(101) > 60` then `Rand(40)` in 31..39 (8.9% per action, not on the 5th action of 294; 297 only in phase 1 with HP >= 50%), then in magic script 450 `Rand(101) <= 20` for the normal magic attack (about 1.85% per action overall). (5) 800/802 event 3 is a chara event: the select hit uses the NPC's current tile, not the 12x10 rectangle. (7) three original-library crashes recorded.


## B23 (Worker A gen 12, 12-07): which slot-summary bytes can crash the slot list / confirm screen

- B23 [OPEN, low priority] The host now hides any save slot whose checksum fails (docs/NOTES.md "Saves"), because the game lists a
  status-3 slot without checking its checksum and drawing a garbage summary crashes (seen: `GetUTF8Char` `0x37bb6c` stack protector
  abort on a bad name byte; a wild string pointer from `DrawLayoutData` `0x3e82a0` via `DrawMemberInfo` `0x3ef3f0` /
  `DrawSaveSlotInfo` `0x3ee738`). To keep the original's behaviour (listed + "Failed to load.") for damaged slots whose summary is
  safe: list every slot byte that `LoadSaveSlotInfo` (`0x3f1db0` / `0x3f1ea8`), the Load/Resume list and the confirm screen
  (member panel, time/gil) read, and for each one the range that can't crash (table sizes, name length limit + which UTF-8 lead
  bytes `GetUTF8Char` accepts, member/job/scenario/map-name ids). V/I as usual.

## B25 (orchestrator for Worker A, 12-07): enhancement feasibility map

- B25 [DONE -> ENHANCE.md] One section per candidate with today's mechanism, change needed, host-only or guest override, risks, size, first step: (1) sharper rendering (the host already draws at output resolution; text is already host-rasterised; filters via `sampler_for`; texture upscale keeps UVs), (2) widescreen (field view size is a variable at `FieldClass+0xc/+0x10`, set from `0x6f458` = 640x384; field has its own centre-origin ortho; tile batch cap 546 tiles; 640x384 hard-coded in 79+ other functions), (3) 60 fps (game already presents at 60 with logic at 30; guest-state interpolation vs gl1 vertex blending), (4) fast-forward (clock scale; config has battle speed/message speed tables at `0x318780`/`0x318798`), (5) UI hooks (`DrawWindow`, `DrawBorderWindow`, `DrawWindowFrame`, `DrawCursor`), (6) filters/shaders/debug leftovers (all stubs). Open leads listed at the end of ENHANCE.md.

## B24 (orchestrator, owner priorities: UI/graphics/enhancements first, mods later): data file catalog

- B24 [PARTIAL -> DATAFILES.md] Inventory of all 2,533 files by pattern with loaders and keys; fully known: ICP/INP image containers (ICP = paletted texture hidden in an RGBA PNG), animation/atlas container (`sysanm`, `field_anm`, ...), window skins, `layout.dat` (UI layout, 14-byte records, virtual 640x384), text tables (`msgN`, `system_message` sections), `mpkh`/`mpk` pack layout, map info header. Partial: `boot_data.dat` records (widths exact, item body mostly mapped, magic/job/monster/command/passive bodies not decoded), `bsc.dat` opcode table, map tile attribute planes + encounter table, audio id tables. Helpers: `tools/datafiles/ffddump.py`, `ffdimg.py`, `pngmini.py`. Open list: DATAFILES.md section 5. Battle, field message and title UI are hard-coded in code (literal coordinates), menus use `layout.dat`.

## B26 (orchestrator for Worker A, 12-07): widescreen map for every screen except the field

- B26 [DONE -> WIDESCREEN.md, with PARTIAL list in its section 11] For gen 14, after A's field widescreen. Per screen family: how it draws today, every 640/384/320/192 site by function and address (positions vs clip vs hit-test), treatment, size S/M/L, order. Findings: everything non-field uses one ortho(0,640,384,0) from `MainScene::Paint` and one viewport from `MainScene::SetViewPort` `0x3f6680` (also called at the start of `Run`), which also sets the touch scale/offset (`+0x674/+0x67c`), scissor ratio and the text viewport size; a "wide canvas" (full-surface GL viewport, ortho(-dx, 640+dx), stored size = surface, old origin/ratio kept) gives centred 4:3 for menus, title, boot, save list, world map, dialogs and battle with no touch change; then a `FillRect` hook (`0x372c4c`/`0x372d44`), a `DrawWindow` edge bleed, a flat-edge `DrawMenuBG` fill (and its two copies) cover the margins. Battle background = one 650x398 picture (656x400 for `btlbg19_x`), no tiling, mirror copies recommended; battlefield is x 0..498 with the command pane at 498..640 (mirror axis 245); `MenuWidget::AddItem` `0x413988` is the single hook for edge-anchoring widgets (draw and hit move together). World map = menu mode 0x10, 384x384 pan/zoom pane, keep centred. Not run: the canvas itself (static analysis + stored shots + one battle trace).

## B27 (Worker M, 12-07): triggers for ActionChainExprosion and EneActionSwap

- B27 [DONE -> TRIGGERS.md B27, one open item]: (a) swap = bsc opcode 0x3c only (`BattleScriptExec` case 0x3c -> kind 0x1d); chain explosion = magic body byte 27 == 11 or itself; self-explosion kind 0x20 = magic body[27] == 10 (magic 323 Self-destruct). (b) **Neither swap nor chain explosion occurs in the shipped data** (no 0x3c in any bsc.dat script; no magic with body[27] == 11): both are dead code; the live relative is kind 0x20 via magic 323, used by enemies 33, 75, 98, 192, 246, 380, 540 (enemy id = bsc category-0 block index, so the monster body has no separate AI-script field; scenario/formation table in B27.3). (c) Fixture = two one-byte or five-byte data patches (bsc.dat offset 5347, boot_data.dat offset 29937) with formation s0:172; no `--force-rand` needed. Open: what the AI params 0/9/13 mean (runtime check), the formation -> map/random-encounter link was not traced.


## B28 (Worker M via the orchestrator, 12-07): widget slides, 3D-view maps, card minigame

- B28 [DONE -> WIDESCREEN.md "B28", DATAFILES.md 3.g.1] (1) Slide animations: `MoveSlide` only writes `MenuClass+0xbd0..0xbe0` and passes `+0xbd4` as `dx` of `DrawLayoutData`; no widget item field; widget items are absolute-position and nothing but `BattleMain` rewrites x after `AddItem` (the 586/480 panel toggle); constants for battle pane, Back/Change, title icon (not a widget), world-map panel, field menu buttons, DrawLR, member icon strip classified as EDGE/SIZE/PANE. (2) The 3D flag is the map-header bool `+0xdc31` read by common event 261 (op 0x42 toggle); 57 maps listed per scenario. (3) Card game = `SetTriggerKeyPush` branch for scn 7 map 350: x box |dx|<28 around `(W/2+x)/W*640`; fix = remove the `/W*640` scaling (`0x3c2974/0x3c297c`).

## B29 (orchestrator via Worker M, 12-07): who draws and hit-tests Back / Change

- B29 [DONE -> WIDESCREEN.md "B29" + corrected B28.2] The runtime test refuted B28.2: Back/Change are **not** `MenuWidget` items. They are entries of the older `MenuClass` widget table (`MenuClass+0x8a4`, 32 x 0x18 bytes `{id,x,y,w,h,flags}`): `AddWidget(id,flags)` 0x406578 reads x,y,w,h from `layout.dat` records (Back 0x186 = rec 390 at 480,341,152x40; Change 0x187/0x188 = recs 391/392 at 8,341; Change jobs 0x189; Yes/No 0x142/0x143; Use/Organize/Discard/Details/Delete ...), `DrawWidget` 0x405ed8 draws them with `DrawButton`, `MoveWidget` 0x3fa9d4 hit-tests the same ints in virtual touch space (no 0..640 clip). **Chokepoint = yes**: add +-dx at the x store in `AddWidget` (`str` at 0x406624; +dx for centre > 320, -dx for centre < 320), or edit the in-memory `layout.dat` records 390..396/400/401 (DrawLayoutData never draws them); draw, label, icon and hit rect move together on all pages including save/load, shop, config, help, formation. Not moved by this: list rows (592 wide, inside the 4:3 panes), config tabs 1/2/3 (real `MenuWidget` items, `AddItem` offset), `DrawLR` arrows (record-based, x+2 and x+w-0x12 of x=0,w=640 pane records), scrollbars (read the record directly). Policy caveat: the bottom strip (Use/Discard/Organize/Back) is one 4:3 row. I list and the runtime list are at the end of B29.5.

## B30 (orchestrator via Worker M, 12-07): flags==0 cells and the Item-page draw sites

- B30 [DONE -> WIDESCREEN.md "B30"] (1) `DrawWidget` flags: bit0 label, bit1 button frame, bit2 grey, bit3 list row; `(flags&3)==0` draws no frame/label, only a press-highlight `FillRect` from the table rect when held. Only `AddWidget(...,0)`: main menu 0x33..0x3c, Job tabs 0x45/0x46, Item 0x93/0x95 (Organize 0x94 is flags 3/7). (2) Item Use/Discard: label `DrawLayoutData(id)` 0x40c1b4/0x40c1cc, frame `DrawBorderWindow` 0x40c268/0x40c2f8 with the rect from `GetLayoutDataParam(id,2/3/6/7)` (no literals), cursor reads record `0x93+[this+0x2bc]` (0x40c310..0x40c390). `DrawLayoutData` id = `w2`, dx added at 0x3e8334 but it draws only labels; label, frame, cursor and hit entry all read the BE s16 at `table + 14*id + 5`, so recommend patching that record x (hook B, from a pristine copy on aspect change) for 0x33..0x3c, 0x45/0x46, 0x93..0x95 and excluding those ids (incl. 0x94) from hook A at 0x406624 to avoid a double shift. Left: 0x93, 0x95; right: 0x33..0x3c, 0x45, 0x46, 0x94. (3) Other flags 0 cells (Job state 1 grid, Equip slot cells, shop Buy/Sell tabs) are pane-internal; config/save/load/Status/Equip buttons are flags 3/7 and covered by hook A. I items listed in WIDESCREEN.md B30.5.

## B31-B33 (orchestrator for Worker M, 12-08): controller-first UI questions Q1-Q62 (docs/CONTROLLER-UI.md §9)

- B31 [DONE -> CTRLUI-B31.md] Q1-Q28 title, dialogs, field, world map, main menu and menu pages; Q29 (Help scroll keys) OPEN for a runtime test.
- B32 [DONE -> CTRLUI-B32.md] Q30-Q46 battle: drawer vs command list, AUTO/PAUSE/ESCAPE toggles, escape guards, target list, scripted win.
- B33 [DONE -> CTRLUI-B33.md] Q47-Q62 shops, save/load, dialogs, name entry, formation, card game, plus the tap/touch wording list.
- B34 [DONE -> CTRLUI-B34.md] Help list for the controller-mode Controls page (Q63-Q67) and Q29 (page view: no up/down scroll; host +0xbe4 write needed).
- B35 [DONE -> CTRLUI-B35.md] Q68 compact save list: scroll is added in MoveWidget, 6 rows at pitch 44 feasible (ids 0x4e24/0x4e25 free, table 32 entries).
- B36 [DONE -> CTRLUI-B36.md] Q69 card game d-pad on a pad: MoveMainProcess bit writer blocked by the sync event + FieldClass+0xe46c; gate host held bits on +0xe46c > 0.
- B37 [DONE -> BATTLE-POS-B37.md] enemy battle x: one base store at 0x39b4b8 (SetBtlEnemyParam), script absolute moves, hand clamp, per-formation left clamp; widescreen-only enemy left shift recipe.
- B38 [DONE -> BATTLE-B38.md] Q71 back-attack roll in InitBtlStatus after SetBtlEnemyParam (shift after 0x383fe4); Q72 only real join = Chaos Elgo script (var3[0x20]==4), Gigantuar run-in is the easy scripted move.
- B39 [DONE -> CTRLUI-B39.md] Q74 battle command list: max 12 commands (typical 5-8), pitch 43 / 5 rows (g=0), taps on scrolled rows hit the right row (CalcTouchIndex subtracts scroll); SetViewEnableItemID = scroll into view.
- B40 [DONE -> CTRLUI-B40.md] Q75 target list = same class + same rect literal 0x16fbb0 as the command list; skill/item list = 0x16f8c0, above the band; full-width bottom windows in skill/target states.
- B41 [DONE -> CTRLUI-B41.md] config empty 4th band = type-7 value frame of 0x1aa (hook 0x3f8584 w6-=65); battle party rows up to 5 (ActivePartyCount 5).
- B42 [DONE -> CTRLUI-B42.md] Q-w1..Q-w7 walk-through: Back to main menu is the game's own (SelectMember stores +0x14=0; write +0x44=1 for the pick); Equipment header = list row -2 (B32 Q43); Change pill 0x187 = X; All pane toggle keys X/Left/Right (Magic); tabs/arrows are code-drawn touch-only (keys 0x82/0x208); world-map Town/Dungeon = widget +0xc28, call CreateWorldMapPlaceList; W3/W4 answered by M.
- B43 [DONE -> GFX-B43.md] graphics B map tiles: one GL_TRIANGLES batch per layer+sheet (2-8 draws/frame), exact integer quad edges (no gaps), UVs inset 0.5 texel (32/31 stretch) + game forces LINEAR in 2D (NEAREST only in 3D view), 512x512 sheets = 16x16 cells of 32x32, no padding; fix = per-cell upscale + UV inset 0.5/k; recognise sheets via textures 0x6c/0x6d or a LoadChipImage hook.
- B44 [DONE -> V113-B44.md] 1.1.3 feasibility: 1.1.3 = same game, same data (2,516 of 2,528 OBB files byte-identical, only text differs; opens main.113.<pkg>.obb by fopen); needs a new Thumb-1 front end (M) + 32-bit guest model (L); data path S; hook port L-XL (242 addresses, 138 mid-function, ~150 struct offsets); gives the owner nothing 1.2.0 lacks.
- B45 [DONE -> V113-HOOKMAP-B45.md + v113-hookmap.tsv] 1.1.3 hook/offset map (PARTIAL): all 242 host guest addresses mapped by enclosing function (all 133 hooked functions exist by name; 103 entries V), 72 call-anchored points V/I, 9 hand-checked hard points, 57 mid-function points still ? (ranges only), ~70 struct offsets by decomp alignment (I), data globals V; hooks need new register bodies (soft-float Thumb-1)
- B46 [DONE -> V113-HOOKMAP-B45.md#B46 + v113-hookmap.tsv] 1.1.3 hook map continued: patch_mid 57 '?' -> 9 (33 V / 24 I; 7 absent in 1.1.3: title icon taps/cloud icon, press-start test, second shop panel), 18 at_call/after_call I -> V, widget x/w/h offsets V; open items 1,2,6-8 and most struct_off still open
- B47 [DONE -> V113-OPEN-ROWS-B47.md + v113-hookmap.tsv] 1.1.3 open rows: 66 of 68 answered (about 52 V / 9 I / 4 ABSENT: title icon taps + cloud icon, press-start area); shop rows 6-8 NOT absent (DrawShopBg tab loop, r6 0xc8/0xc9); layout.dat table GC+0x488dc, ids same; BTLACT BC+0x180 stride 0x780, enemy flag +0x10; formation +0x6304/+0x6308; DrawTimer struct = FieldClass itself; runtime checks for M listed. Open: rows 4, 5 (InitMenuItemCtrl 0xd2a64 loop points). Ghidra v113 DAT_ labels = vaddr+0x10000.
- B48 [DONE -> V113-CTRLUI-B48.md + v113-hookmap.tsv] 1.1.3 controller-UI blockers: 16 of 17 answered (14 V / 1 I); SetKeyData 0xbb874, key words GC 0x16644/48/4c (App +0x18/+0x1c held/trigger, +0x20/+0x24 inputs; MainScene::Run calls getKeyEvent per frame and wipes +0x18/+0x1c, Back = return 2); CalcDir/CalcSubDir contract same (pressed flag pad+0xb not +0xf); back attack BC+0x7390, battle state +0x63c4; dialog/purchase/save bytes GC+0x48938/0x48544/0x48a58; Ghidra sizes wrong for ItemFunc/SaveSceneExec/StartBattleMenuSkill; config Control row present (InitMenuItemCtrl 0xd2e80..). Open: item 17 ('2 hidden menu rows' origin unknown).
- B49 [DONE -> V113-CTRLUI-B49.md] 1.1.3 list hand site = 0xd062a (not 0xd0624: r6 loaded after), r6 = list, hand row [sp+0x68], col [sp+0x64], DrawMoveCursor bl 0xd0706; JobsMenuListControl hand flag +0xa1, origin +0x44/+0x48, cell +0xb8/+0xbc, frame +0xf8, sel +0xe0; JobsMenuItemListControl has child MenuItem pointer array +0xa0 (count +0x9c, stride 4), selection +0xc8 V.
- B51 [DONE -> V113-LOOK-B51.md] 1.1.3 look sites Lb2-Lb5: 56 sites (49 V / 2 I / 1 ABSENT cloud icon); TOUCH TO START = 0xbe572 (TSV had 0xbe4d2 = progress caption) - must hide in controller mode; GC gfx 0x164dc; g_ActivePartyCount var 0x28c0e0 (GOT 0x289750); shop/config rows collapse into loop sites; 9-arg ctor/FillRect last slot [sp,#0x10].
- B50 [DONE -> V113-LOOK-B50.md] 1.1.3 look sites Lb1: 63 sites (61 V / 2 I); TSV fixes: 0x3f4c08/0x3f4d6c swapped (-> 0xd05c8/0xd0260), 0x3fdd6c -> 0xd73f2, 0x3fd7e4 -> 0xd71d6; CUI_ITEM_B8 must split (list header +0xa8 vs MemberInfoItem hand +0xa0); 6 DrawBorderWindow sites are DrawEdge(this, layoutId) in 1.1.3 (no x: skip the call); open: JobsMenuButton type-0 label alpha (runtime check).
