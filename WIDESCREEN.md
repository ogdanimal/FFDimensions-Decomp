# Widescreen for every screen except the field (B26)

Written 2026-12-07 by worker B for Worker A (gen 14 plan). Addresses are image offsets; `Class+X` are byte offsets.
**V** = read in the code or measured in a headless run, **I** = inferred. The field pass itself is A's gen-13 work
(`ENHANCE.md` section 2); here the field only appears where its UI shares a chokepoint with other screens.
Nothing was changed in the code. Measurements: `build/gen13/scripts/scene.sh` fixtures at 1280x720 with `FFD_GL_TRACE`
(battle frame 1560 = Goblin fight, 104 draws), plus the stored `build/gen13/base-shots/1280x720/*.png`.

Notation: `W` = logical width = 384 * (surface w / surface h) (16:9 gives 682.7), `dx = (W - 640) / 2`.
"Virtual" = the game's 640x384 coordinate space.

## 0. Summary

| Screen family | How it draws today | Treatment | Size |
|---|---|---|---|
| Common (wipes, fades, dialogs, sprite queue) | 640x384 ortho, one `FillRect(0,0,640,384)` per fade | wide canvas + `FillRect` hook | S |
| Boot logos, title | white / black `FillRect`, content centred | fill only | S |
| Menus (layout.dat screens), name entry, config | `DrawMenuBG` gradient + `DrawLayoutData` + literal windows | centre the 4:3 content, widen the gradient; optional edge anchoring of Back/Change | S (centre), M (anchor) |
| Save / load list | own copy of the gradient + `DrawLayoutData` | same as menus (+2 gradient copies) | S |
| World map (menu mode 0x10) | 384x384 pan/zoom pane + 252-wide side window, no bg | keep centred, fill the margin; do not widen the pane | S |
| Battle | 654x398 background picture, actors in x 0..498, edge-to-edge windows | centred 4:3 + mirrored bg + window bleed; then anchor the command pane | M, then M |
| Field UI (timer, minimap, money, message, YES_NO) | literal positions, mostly centred or right-anchored | centred ones follow the canvas; right-anchored ones need `+dx` | M (with A's field work) |
| Touch | one scale + offset pair in the touch panel | none if the canvas keeps the old ratio/offset; margin taps need rect widening | S |

**Central finding.** Everything except the field is drawn through **one ortho(0,640,384,0) set in `MainScene::Paint`** with one
viewport from `MainScene::SetViewPort`. Touch positions, scissors and text placement all derive from the same
viewport numbers. So a **single canvas change (section 1)** gives a wide screen on which every non-field screen is the
centred 4:3 picture, and the remaining work is making the screen-covering fills reach the new edges (3 hooks) and,
where wanted, anchoring widgets to the edges. A per-screen x-offset is **not needed** for the centred result; it is only
needed for edge anchoring.

## 1. The canvas (the chokepoint) (V)

- `MainScene::SetViewPort` (`0x3f6680`) is called **twice per frame**: at the start of `MainScene::Run` (`0x3f678c`, before the
  touch update and the logic step) and in `Paint` (`0x3f69bc`). It does five things: GL viewport = letterbox
  (`MtxGraphics3D::SetViewPort` `0x370f3c`, which also stores origin/size at `MtxGraphics3D+0x4c0/4c4/4c8/4cc`);
  `MtxGraphics3D::SetScreenRatio` (`0x371128`, stores `(640/vpW, 384/vpH)` at `+0x5b4/5b8`, used by `SetScissor`);
  the **touch scale** `(640/vpW, 384/vpH)` at `GetTouchInfo()+0x674` and the **touch offset** `(vpX, vpY)` at `+0x67c`;
  and `App::setScreenRatio` (`0x3ada34`, `App+0x178..0x18c`). `render` writes `+0x674` too (full-surface ratio) but
  `SetViewPort` runs after it and overrides it; `Run` resets `+0x674/+0x67c` to identity **after** `App::run`
  (so touch values read by anything outside the logic step are raw).
- `Paint` then calls `Set2DModeMatrix(640, 384)` (`0x371b98`: ortho(0,w,h,0), z 0..1024), runs the whole scene
  (`App::draw` -> `GameClass::draw` `0x3d8600` -> `MainDraw` `0x3d8b78`), restores the full-surface viewport
  (`SetFixViewPort` `0x370d70`) and draws the border art (textures 7/8 = `left.png`/`right.png` 199x512, 9/10 = `top.png`/`bottom.png`
  1024x128) when letterboxed.
- Touch read: `MtxTouchPanel::GetPosition` (`0x37fb9c`) = `(raw - [+0x67c]) * [+0x674]`; `GetHitTouchRectID` (`0x37faac`),
  `GetHitStartTouchRectID` (`0x37fbbc`), `CalcMovePosition` (`0x37fcec`), `CalcMoveLength` (`0x37fd5c`) use the same pair. These
  are the **only** screen-to-virtual conversions (the other hits in a search for `0x674` are `Run`, `render`, `Initialize`
  and `StartBattleMenuEquipChange`, which only sets it). Text: `MtxGraphics3D::DrawString` (`0x374124`) / `DrawStringR`
  (`0x3746d4`) / `UnProject` (`0x374480`) read the viewport **size** (`+0x4c8/4cc`) to turn clip space into pixels,
  `App::initFont` (`0x3adaa8`) takes `min(vpW/640, vpH/384)` for the font scale, `SetScissor` (`0x370fa8`) uses `+0x4c0/4c4`
  (origin), `+0x4cc` (height) and the ratio at `+0x5b4/5b8`.

> **Superseded in gen 14 (M).** The plan below (override `SetViewPort` / `Set2DModeMatrix`) was not used. The canvas is done in gl1: `gl1_set_canvas` widens the clip rectangle of every game draw made under the game's own letterbox viewport, so the game's stored viewport, touch numbers, scissors and `DrawString`'s viewport size stay the old 4:3 box. See NOTES.md "Widescreen gen 14".

**Recommended canvas ("wide canvas, centred 4:3", I that it is consistent; the text path is the only part to test first):**
1. Override `MainScene::SetViewPort`: GL viewport = the whole surface; with `s = Sh/384`, `dx = (Sw/s - 640)/2`:
   `+0x4c0/4c4` = the **old** letterbox origin `((Sw - 640 s)/2, 0)`, `+0x4c8/4cc` = the **whole surface size**,
   `+0x5b4/5b8` and touch `+0x674` = the old `(1/s, 1/s)`, touch `+0x67c` = the old origin. Then virtual x = 0 is still where
   the old 4:3 box starts, touch and scissor numbers are unchanged, text placement is right because the size read by
   `DrawString` is the size of the GL viewport the ortho spans.
2. Override the `Set2DModeMatrix(640, 384)` call in `Paint` to ortho(-dx, 640+dx, 384, 0). Virtual x now spans `[-dx, 640+dx]` and
   every old coordinate keeps its meaning.
3. Skip the border art in `Paint` when `dx > 0`.
4. The field pass (A) keeps its own ortho and viewport and returns to this canvas before `DrawMainProcess`'s UI part
   (`ENHANCE.md` step 2).
For `W < 640` (portrait) keep the old letterbox.

Without 1-4 touching `App+0x178..0x18c`: **I** that nothing important reads them (no named reader; `initScreenRatio` `0x3ad9a8`
is the init version using `GetScreenWidth/Height`). Check with a trace once if a UI oddity appears.

## 2. Chokepoints for covering the margins (V)

| Hook | Address | What it fixes |
|---|---|---|
| `MtxGraphics3D::FillRect(x,y,w,h)` and the 4-colour overload | `0x372c4c`, `0x372d44` (wrappers `GameClass::fillRect` `0x3ad5e0`, `GameClass::FillRect` `0x3dc460`, `App::fillRect` `0x3ad8b8`) | all full-screen fades, wipes, flashes, black/white backgrounds (list below). Rule: a rect with `x <= 0` grows left to `-dx`, one with `x + w >= 640` grows right to `640+dx` |
| `GameClass::DrawWindow` | `0x3e1998` (overload `0x3e1868`) | full-width window bands (battle top/bottom messages, skill info, menu band): same edge-bleed rule; the 9-piece frame stretches, corners keep size |
| `SpriteClass::BoxFSet` / `BoxSet` | `0x41b244`, `0x41b1e8` | the battle transition bars and `ErrorScene`; same rule |
| `GameClass::DrawMenuBG` | `0x3ea110` | the menu gradient (and the two copies in `DrawSaveSlotList` `0x3ee314` and `DrawSaveSlotInfo` `0x3ee738`): draw a flat quad of the edge colour in `[-dx,0]` and `[640,640+dx]` instead of stretching the gradient |
| `BattleClass::DrawBtlBg` | `0x386d64` | the battle background (section 5) |
| `MenuClass::MoveSlide` | `0x403140` | the slide-in offset of menu pages is `0x280` (640) per page, `+0xbd4` steps of `0xa0`; make it `640 + dx` or the old page stays visible at the edge during the slide |

**Full-screen 640x384 fills (all found by walking every `FillRect` call with 0x280/0x180, V):** `GameClass::draw` x2 (`0x3d8600`,
the black clear and the "no scene" fill), `BootSceneDraw` `0x3db7a0` (white), `TitleSceneDraw` `0x3db8f4` x3 (black, the dim
behind the 2000 dialog, the fade), `SaveSceneDraw` `0x3db678`, `DrawWipe` `0x3dc248` (wipe type 0 = four coloured full-width
bars, types 1/2 = fade to white/black), `MenuClass::DrawMenu` `0x409c50` (fade in/out), `DrawItemDetail` `0x409944`,
`PurchaseScene::Draw` `0x4168fc` (bg, band 0,28,640,300), `PasswordScene::Draw` `0x417f50` (both look dead, FLOW.md),
battle: `BattleSceneDraw` `0x384fd8` (black/white fades, pause dim), `BattleDraw` `0x385244` (screen flash), `BattleResultDraw`
`0x3855cc`, `ScreenEffectDraw` `0x387204` (called with width `0x280` at 3 sites in `BattleDraw` and one in `DrawBtlBg`), `BattleScaduelTelepo`
`0x391508`; field (A): `SceneDraw` `0x3b0328`, `DrawMainProcess` (poison/floor damage tint), `DrawMoveTriggerDamage` `0x3bf164`, `DrawFlash`
`0x3c13a0`, `DrawEncountEffect` `0x3c13fc`, `DrawFade` `0x3c5f60`, `DrawFar` `0x3c97dc` (offset by the scroll).
One `FillRect` hook covers all of these; only `DrawMenuBG` and its two copies need the flat-edge variant.

## 3. Menus, name entry, config, save/load

**How they draw (V).** `MainDraw` shows `MenuClass::DrawMenu` (`0x409c50`) whenever the menu-active byte (the MenuClass object at `lVar3+0x34460`, byte 0) is set, else the scene. `DrawMenu` switches on mode `+0x10`: 0 and 7/9 main menu (`DrawMainMenu`), 1 `DrawJob`, 2
`DrawAbility`, 3 `DrawItem`, 4 `DrawMagic`, 5 `DrawEquip`, 6 `DrawStatus` + `DrawLR`, 8 `DrawConfig`, 10 only `DrawMenuBG`, 0xb help
(`DrawHelpColumn`/`DrawHelpPage`), 0xd `DrawShop`, 0xf `DrawNameInput`, 0x10 `DrawWorldMap`; then the black fade `FillRect(0,0,640,384)`.
Every one of them except the world map starts with `GameClass::DrawMenuBG` (`0x3ea110`): two `FillRect(.., 320, 384)` halves, colours
`0xff382018` at the left edge, `0xff9c5c50` at x = 320, `0xff382018` at the right edge (horizontal gradient). Content is
`DrawLayoutData` (`0x3e82a0`, `layout.dat` records; the call takes `(id, dx, dy)` and adds them to the record x/y, almost all
callers pass 0,0), `DrawWindow`/`DrawBorderWindow` with literal rects and `JobsMenu*` widgets (`MenuWidget`, section 6).
Image (1280x720 base shot): the main menu windows run edge to edge with the Change and Back buttons in the bottom corners.
The `layout.dat` anchor flags (bits 0-2: 2 = centre, 4 = right edge by width) are relative to the record's own x and width, never to the screen edge (V, `DrawLayoutData`).

**Hard-codes (V unless I).**
- positions: all `layout.dat` records; `DrawWindow` literals in `DrawMenu*`; `DrawLR` `0x40f06c` (L/R member arrows; I: positions not read);
  `CalcPlayerIconTapIndex` `0x403328` (member tap rects at `640 - n*44`, right-aligned strip: `SetTouchRect(x=640-44n, 0, 44, 24)`).
- clip/cull: `DrawWidget` `0x405ed8` (list scissor `0,y,640,h`: widen to `-dx..640+dx` only if lists are widened); `DrawMenu`/`DrawJob`/`DrawItem`/`DrawMagic`/`DrawEquip`/`DrawAbility`/`DrawStatus` hits for `0x280`/`0xc0` are mostly item-table sizes and
  column offsets, not screen edges (I, checked `DrawMenu*` call lists, not each constant).
- hit-test: `MenuWidget::Update` (`0x4134a4`): a release is accepted only while the touch is inside `(0,0,640,384)` (an
  `IsPointIn` on the virtual position); a touch in the new margins is outside, which is harmless (ignored as "left the
  screen"), but a drag that ends in the margin cancels the press (I: a one-line widening to `[-dx,640+dx]`).
- everything else in `DrawMenu`: the slide pages (`MoveSlide` `+0xbd4`).

**Treatment.**
1. Wide canvas + a `DrawMenuBG` edge-fill: all `layout.dat` screens become the 4:3 menu in the middle of the gradient, no layout edit,
   no per-screen offset (S). `layout.dat` records **can** be shifted by one offset per screen (the `dx` argument of
   `DrawLayoutData`), but with the canvas change that is unnecessary: use it only for edge anchoring
   (a hook that adds `-dx` to records with `x + w/2 < 320` and `+dx` otherwise would do a "left half left, right half right"
   split; wrong for list windows that span 0..640, so apply by record id or by `type 3` only; I, not tried).
2. Optional, M: Back/Change buttons are widgets (`JobsMenuButton` at the bottom corners): anchor them with the widget rule of section 6.
3. Name entry (`DrawNameInput` `0x40f4ac`, `NameInput` is layout 3 + touch keys; the key grid is `layout.dat` + `MenuWidget` items,
   gamepad.md: touch only) and config (`DrawConfig` `0x40f1d0`, layout + widgets): same as 1.
4. Save/load list (`SaveSceneDraw` `0x3db678` -> `DrawSaveSlotList`/`DrawSaveSlotInfo`/`DrawSaveSlot` `0x3eeb7c`): they repeat the gradient
   with their own `FillRect` pairs (`0x3ee314`, `0x3ee738`), so the flat-edge variant has to run in those two as well (S).

## 4. Title, boot, dialogs, wipes

- **Boot** (`BootSceneDraw` `0x3db7a0`): white `FillRect`, then `SQUAREENIX.png` / `MATRIX.png` (both 640x384, white background) centred with
  `(640 - w)/2`; S, fill hook only.
- **Title** (`TitleSceneDraw` `0x3db8f4`): black fill, `MtxEfcCtrl` effect for the logo art (`TitleLogo.png` 398x274 is the visible logo in the
  base shot; position `GameClass+0x169f8`), "TOUCH TO START" string centred at x = 320 (`0x140`) y 332, copyright bar centred at
  `(0x27e - w)/2`, menu widgets (`MenuWidget` at `+0x169e8`, hand cursor from the widget x), a 64x64 icon at (572, 4) (right-anchored),
  the 2000 dialog = dim fill + window (196,106,248,172). Treatment: fill hook; the rest stays centred; move the icon with the right-anchor rule (S).
  Touch-only buttons (GAMEPAD.md) are widgets: hit rects follow the draw position, nothing to do.
- **Dialogs** (`DialogDraw` `0x3dc084`, `MainDraw`): title string centred at 320, y 112, multiline at x 320, widget row, plus the 0x95 icon;
  it writes `0x280` into `GameClass+0x17584` (meaning unknown, I: a width used by the 2-button layout; read-check before changing W; **open**).
  Centred; no change under the canvas (S).
- **Wipes** (`DrawWipe` `0x3dc248`, drawn last by `MainDraw` for every scene change): 3 types, all `FillRect` full-width bars; the fill hook is enough (S).
  The y numbers (-76.8, 268.8, 460.8) are heights only.
- **Sprite queue** (`SpriteClass::Draw` `0x41aa74`, drawn after the scene by `MainDraw`): a deferred 2D list with its own offset (`SetOffset` `0x41aa6c`);
  used for battle text/boxes (`BoxFSet`, `LayoutDataSet`). Items carry virtual coordinates; the fill/bleed hooks above apply to `BoxFSet`.

## 5. Battle

**How it draws (V).** `BattleSceneDraw` (`0x384fd8`) switches on state `+0x6de8`: 0 black fill, 1 fade-in (white overlay) over `BattleDraw`, 2 main,
3 `BattleDraw` + `BattleResultDraw`, 5 pause (dim fill + window (240,168,160,48) + "PAUSE"). `BattleDraw` (`0x385244`), all 2D, depth off:
1. `DrawBtlBg` (`0x386d64`): texture slot `0xc` = `btlbg<N>_<k>.dat` (47 files, INP = PNG after a 4-byte tag; **650x398 px** (43 files),
   650x399 (`btlbg18_0`), 656x400 (`btlbg19_0..2`); GL texture 1024x512). It is **one picture, not a tile**: sky/horizon top,
   floor below (grass, snow cloud, ship deck, water, desert, rock; looked at 6 of them, plus the base shot). Drawn as one quad at
   `x = (640 - 1.0*(w+4))/2 ~ -7`, `y ~ -7`, size `(w+4) x h` (UV = the content rect 650x398, so about 0.6% stretch), shifted by the
   shake offsets `+0xe8/+0xec` when `+0xe4` bit 0; in state 1 it is scaled up to 1.25 around its centre and tinted (fade-in zoom).
   So the art is **only 10 px wider than 640**, no extra margin exists. Then the two `MtxEfcCtrl` background effects (`+0x28/+0x30`) and
   `ScreenEffectDraw(..., 0, 0, 0x280)`.
2. Actors: `PushMatrix`; when `+0x7de8` bit 2 is set (back attack: whole field mirrored) `Flip(1)` + `Translate(-490, 0, 0)`: the mirror axis is x = 245,
   i.e. the **battlefield is x 0..~490**, not 0..640. Particles, sprite manager (party, enemies, effects), `StatusDispDraw` (damage numbers and
   status icons attach to the actors, so they move with them; `0x385244` only calls it), then a second sprite pass for effects with slot >= 7.
   `PopMatrix`; screen colour flash `FillRect(0,0,640,384)` and `ScreenEffectDraw`.
3. UI in virtual coordinates: `TopMessageDraw` `0x387360` (window 0,0,640,32), `BottomMsgDraw` `0x3874cc` (0,275,640,109), `DrawPlayerParamWindow` `0x387f48`
   (window (168,275,472,109)), `DrawEnemyParamWindow` `0x388654` ((0,275,168,109)), `DrawPlayerParamWindowTargetMode` `0x38778c` (0,275,640,109 + frame 0x27a),
   `DrawSkillInfoWindow` `0x387bc0` (0,275,640,25 and 0,300,640,84), `BattleMenuDraw` `0x388740` (bands (0,95,640,173) / (0,56,640,216)),
   `BattleResultDraw` (top bar (0,0,640,32) + panel (48,53,544,200), centred), `BattleScaduleWinDraw` `0x3888a8` (ATB list), the pause window,
   and the command menu = `MenuWidget` (`BattleClass+0x6e38`) of `JobsMenuButton`s (menu button/label at (498,8), the attack list at (498,54) 136x43 per row,
   `StartBattleMenu` `0x38670c`, `BattleSceneInit` `0x382470` builds them with literal `x, y, w, h`; the `DrawBattleMenu*` helpers are dead, B21).
   Measured positions (trace, 1280x720): bg quad -7..647 x -7..391, enemy quads 140..240, party quads 376..460, so actors sit in x 140..460.

**Actor positions (V).** Party home x: front row `400 + slot*12` (view mode 0) or `440 + slot*8` (mode 1), back row `412` / `460` + slot step
(`AppearBtlCharacter` `0x399f20`); y from `+0x7e8`. Enemies: `form.bin` rows `(id, x, y, flag)` loaded by `LoadFormation` `0x3aba3c` into
`BattleClass+0x6cf0 + i*0x10` (max 8, e.g. formation 120: (192,140), (48,140)), copied to `BTLACT+0x7e4/0x7e8` by `SetBtlEnemyParam` `0x39b1ac`; the party entry
animation walks `+0x110` (272) px; attack runs are relative to the target. `CheckEnemyPosition` `0x3919a4` only tests overlap between enemy sprites.

**Hit tests (V).** `SelectTargetExec` `0x393434`: background rect (0,0,498,384) priority 10000 and the back/cancel rect (498,274,142,110); `BattleMenuMain`
`0x39410c`: (0,38,498,346) and (498,274,142,110); `BattleMenuSkill`/`Item`/`EquipChange` (`0x3949d8`, `0x394f34`, `0x3954bc`): (0,0,640,384). Per-target rects
come from the sprite boxes (`fVar24 - fVar26*0.5`, ...). All in the virtual 640x384 space, so they stay right with the canvas.
Rects that mean "anywhere on screen" should become `[-dx, 640+dx]` (the three 640x384 ones and the background rects when edges are anchored).

**Options.**
- **A. Centred 4:3 + extended background (S).** Canvas change, `FillRect`/`DrawWindow` edge bleed, and in `DrawBtlBg` draw two mirrored copies
  (the DrawImageEx flag word has mirror bits 0-7, RENDER.md) at `x - (w+4)` and `x + (w+4)` when `dx > 0`. The art mirrors cleanly (horizon, grass, ship deck, water and
  desert: sides are symmetric or continuous; the picture has no tile seam to hide because it is one image). Cost: one extra draw per side; `dx` max about 360 (32:9) < 654, so
  one copy per side is enough. Windows with edge bleed make the bottom row run to both screen edges (the enemy window grows left, the player window grows right); text inside keeps
  its 4:3 positions. Result: the battle fills the screen; the command pane sits at 4:3's right edge, `dx` away from the screen edge.
- **B. A + anchor the command pane and menu button right (M).** `JobsMenuButton`s at x >= 498 (the whole pane: label (498,8), list (498,54), the (498,274) back rect) move `+dx`
  with the widget rule (section 6); target-select rect (0,0,498,384) becomes `(-dx, 0, 498+2dx, 384)`. Actors stay: the field area `[0..498]` plus both margins is `498 + 2dx`
  wide with the pane at its right end, and the actor cluster (centre ~ 300) lies in the middle (I). The mirror axis 245 (back attack) is inside the 4:3 frame, so it stays valid.
- **C. Spread formations (L, not recommended for v1).** Enemy x is data (`form.bin`) and party x is literal in `AppearBtlCharacter`, but the entry animation (+272),
  the attack-run offsets in `ChrActionStart`/`ChrActionAttack`, the mirror (`490 - x`, also in `BattleDraw`'s icon and `DrawMenuActCursor` `0x387704`, `BattleMenuMain`)
  and effects positioned from the actors all assume this geometry; a spread would need an x remap in the position-setting functions plus every `490`/`498` consumer
  (`BattleDraw` `0x385244`, `SelectTargetExec`, `DrawMenuActCursor`, `BattleMenuMain`). Only worth it if the owner wants it.
- Effects and flashes: screen-wide effects use `ScreenEffectDraw`/`FillRect` (hooked). `MtxEfcCtrl` effect art that is meant to fill the screen (background effects `+0x28/+0x30`)
  has its own size in the data (`feefc.dat`/`efcimg*`); **not measured** which ones are 640 wide (I: a few "background tint" ones). Damage numbers/status icons move with the actors.
- Zoom intro: scale 1.0..1.25 around the picture centre (`fVar5` in `DrawBtlBg`): with mirrored copies drawn at the same scale and centre the seam stays aligned (I).

## 6. Widgets (JobsMenu*, MenuWidget) and the anchor rule (V)

All command menus, the title buttons, the dialogs, YES_NO/DIVERGE lists, battle lists and the field menu button/slide pad are `MenuWidget`
(`0x41325c`, items in a linked list at `+0x20`) of `MenuItem`s (`0x411c60`; position floats at item `+0x28/+0x2c`, size `+0x30/+0x34`).
`MenuWidget::Draw` (`0x4138e4`) pushes the matrix, sets the scissor at the item rect and translates to the item origin; `Update` (`0x4134a4`) tests
touches against the same rect. Positions are literals at construction (`JobsMenuButton(type, id, ?, text, x, y, w, h)`). So **one hook on `MenuWidget::AddItem`
(`0x413988`) that adds an offset to `+0x28` before the item is used moves draw and hit-test together.** Rule candidates: by x centre (`< 320` -> `-dx`, `> 320` -> `+dx`),
or an explicit table keyed by the widget owner (battle pane, title icon, field menu button). Animated slides (`MoveSlide`, `JobsMenuSlidePad::Update` `0x419278`,
which also uses 384.0) move items after creation: apply the offset where the base position is set, not in the per-frame move (**open**: not traced which fields the slides write).

## 7. World map (menu mode 0x10) (V)

Not a field/3D path: `MenuClass::DrawWorldMap` (`0x40f640`) in the menu shell. It draws texture `0xb` = `sys_etc_img0_0.dat` (512x512 map) through a **scissor (0,0,384,384)**, scaled
by `384/imageW * zoom` (zoom 1..3.5, `MenuClass+0xc60/0xc64`), translated by the pan `+0xc58/0xc5c`; place markers are `FillRect`s and icons
in map coordinates (`18 + k*(w-36)/n`); then a window at (388,44,252,292) and two `MenuWidget`s (`+0xc28`, `+0xc30`) (buttons at x 388 and 514, 126x40). There is no
background fill (black clear shows around). `ExecWorldMap` (`0x401f10`, 16 uses of 384.0 and two 192.0): pan clamp `min(0, max(pan, 384 - zoom*384))`, centre-on-selection `192 - ...`,
drag with current/start positions (`GetPosition`). `SetWorldMapParam` (`0x3fa330`) builds the widgets and loads the texture.
Treatment: **keep the pane square and centred** (widening the pane needs the 16 constants and shows nothing new: at zoom 1 the whole map already fits in 384x384). Fill the margins with the
same black (already; **owner 12-08: flat menu edge colour, done, NOTES "world-map gap fill"**) or the menu gradient (`DrawMenuBG` could be called first; I that no state depends on it). With the canvas change: no work (S). Optional: anchor the right panel (window + two
buttons) with the widget rule and the `DrawWindow` literal `0x184` (M). The standalone viewer `--field-mode 0x30007` (README) uses the same shell.

## 8. Field UI that shares the canvas (V positions, for A)

`DrawMainProcess` (`0x3b5124`) draws after `DrawMapField`: `DrawTimer` (`0x3ca5e8`: x `0x22e` = 558 right-anchored, slides to centre `(640 - w)/2`, y `0x16e` = 366),
`DrawMiniMap` (`0x3caf38` and parts; x `0x202` = 514 right-anchored when `g_FiledMiniMapPosition` is set), `DrawMapName` (`0x3bf080`: string centred at 320, y 26),
`DrawSentence` (`0x3c6f58`), `DrawMoneyWindow` (`0x3ca910`: top or bottom by `FieldClass+0x368`, `0x10c - h`), the field menu widget (`+0xfbd8`: menu button, `JobsMenuSlidePad`), `DrawFade`,
`DrawMessage` (`0x3c5184`) and `DrawMessageSelect` (`0x3c58b0`).
- Message window: `DrawMessageWindow` (`0x3c5804`) = `DrawWindow(x = param + 0x50, y, 0x1e0, 0x5c)`, so a **480-wide window centred at 320**; name tag `DrawMessageName` (`0x3c52ac`) at the same x; text `DrawMessageText`
  (`0x3c53d4`); the "more" arrow icon `0x95` at literal x 544. `DrawMessage` passes `param = 0` for all three: **a ready-made x-offset argument**, set it to `dx` if the field canvas
  is left-origin, nothing if it stays centred.
- `StartMessageSelect` (`0x3c490c`) creates the YES_NO/DIVERGE list as one `JobsMenuListControl` with x computed from the longest string (centred in 640, I from the shape `iVar5`, `0x50`, `0x30`, `0x124`)
  and y `92` (top) or `0x124 - h` (bottom): centred, so fine with the canvas.
- Touch: `SetTriggerKeyPush` (`0x3c26d0`) converts event positions to the 640 touch space with `/W * 640` and `/H * 384 - 26`: under a wider field view this assumes touch x maps to **the whole** view; with the
  canvas keeping `x = [-dx, 640+dx]` it should become `x_virt = x_view - dx`. The effect placement in `MoveScript` `0x3d292c` already uses `(W - 640)/2`.
- Everything the field draws at literal 640/384 (fades, `DrawFar`, flash, encounter effect) is in the `FillRect` list of section 2.

## 9. Touch summary

- One conversion pair (`+0x674` scale, `+0x67c` offset) plus `GetPosition`/hit functions; the canvas of section 1 keeps both unchanged, so **no touch code changes outside the field**.
- Hit rects registered with `SetTouchRect` are virtual; "whole screen" rects (`0,0,640,384`: battle skill/item/equip, `MenuWidget::Update`'s inside-screen test) should widen to `[-dx, 640+dx]`; otherwise taps in
  the margins just do not hit (safe). `CalcPlayerIconTapIndex` (`0x403328`) is right-anchored at 640: its rects follow the draw only if the draw is anchored identically (they are at the 4:3 edge now).
- Gamepad cursor (`padui.c`, GAMEPAD.md): rects only; with the canvas nothing changes; with anchored widgets the pad reads item rects, so anchoring through `AddItem` keeps pad and touch consistent.
- `main_sdl.c` long-press settings gesture uses the old border: it must use "outside the 4:3 box" or another trigger (ENHANCE.md step 7).

## 10. Order for gen 14

1. **[DONE gen 14, cb35b3d; done in gl1, see NOTES.md Widescreen gen 14] Canvas** (section 1) + `FillRect` edge hook + skip border art: boot, title, menus, save list, world map, dialogs, wipes, battle all become correct "centred 4:3" (S, one session, test with
   `scene.sh title/menu/battle/world`; first check: text placement and scissors on the menu fixture).
2. **[DONE gen 14, cb35b3d + 4c9478a] `DrawMenuBG` (+2 copies) flat-edge fill** and `MoveSlide` width (S).
3. **[DONE gen 14, cbeadce + follow-up] Battle A + the owner's anchor decision**: `DrawBtlBg` mirrored copies, `DrawWindow` (battle only) / `BoxFSet` bleed, command pane anchored by `AddItem` + the two `BattleMain` stores (`ENHANCE_PRE`), `SetTouchRect` literals and `MenuWidget::Update`'s press test widened. See NOTES.md "Widescreen gen 14, step 3".
4. **Widget `AddItem` anchoring** (M): battle command pane and menu button, Back/Change, title icon, world-map side panel, field menu button; update the three whole-screen touch rects.
5. **[DONE gen 14, 1c6d7fe]** Field UI items from section 8: timer +dx (slide share), minimap translate +dx / -dx by corner, money window -dx; message window and select lists stay centred (see NOTES.md step 5).
6. Only on request: spread battle formations (L), anchor individual `layout.dat` records, widen the world map pane.

## 11. PARTIAL / open

- Which `MtxEfcCtrl` battle effects (and `feefc`/`efcimg` art) are drawn at literal 640x384 (not enumerated).
- Fields the slide animations write in `MenuClass::MoveSlide` / `JobsMenuSlidePad::Update` (base vs per-frame) before an `AddItem` offset.
- `GameClass+0x17584 = 0x280` written by `DialogDraw`: reader not found.
- Constants `0x280`/`0x180`/`0xc0` in `DrawJob`/`DrawItem`/`DrawMagic`/`DrawEquip`/`DrawStatus`/`DrawShop*`/`DrawHelp*`/`ItemFunc`/`JobFunc`: item-table sizes vs screen coordinates not individually classified
  (the screen ones are `FillRect`/`DrawWindow`/scissor, listed above).
- Not run: a trial of the canvas (only static analysis plus the stored 1280x720 shots and one battle trace); the text path (`DrawString` with a wide stored viewport size) is the item to prove first.
- Boot/`PurchaseScene`/`PasswordScene` screens are listed for fills only (no callers verified).

## B28 (12-07, for Worker M): widget slides, constants for the step-4 screens, card minigame hit test

> Orchestrator check 12-07 (static, Capstone over .text + raw u64 search): `JobsMenuButton::SetParam` 0x3abe94 and `SetNextViewMode` 0x3c3784 have no direct b/bl, no adrp+add address load, and no data pointer (vtable/RELATIVE); their only u64 occurrence is their own .dynsym export entry. With B's PLT check, "no caller" is **V**.

V = read in code/data, I = inferred. Addresses are image offsets. Item = `MenuItem` (0x411c60) subclass in a `MenuWidget` list.

### B28.1 What the slide animations write (answers section 11's first open item)

**Item struct (V, from the constructors and `MenuWidget::Update`/`Draw`):** `+0x28/+0x2c` position x/y (floats, parent-local = screen), `+0x30/+0x34` size,
`+0x48/+0x4c` a copy of the size from the constructor (no stored base position exists), `+0x38/+0x3c` extra press margin (x/y) used for the press-start test,
`+0x58/+0x60/+0x68` touch start/current/previous in item-local coordinates (`TouchDown` fills all three), list controls add `+0x40/+0x44` scroll velocity and
`+0x50/+0x54` scroll offset (children are drawn translated by the scroll, not by moving the item).
`MenuWidget::Draw` (`0x4138e4`) translates by `+0x28/+0x2c` each frame and sets the scissor from the same four floats; `MenuWidget::Update` (`0x4134a4`)
subtracts `+0x28/+0x2c` from the touch each frame and tests `0..+0x30`, `0..+0x34` (press start: `-+0x38 .. +0x30+2*+0x38`). **So the hit rect is recomputed from the
same fields every frame; whatever is in `+0x28` when the frame runs is used for both.**

**Who writes `+0x28/+0x2c` after the item exists (V: scan of every `str s*,[x*,#0x28/0x2c]` plus the struct stores in the whole library):**

| Writer | Address | What | Effect of an `AddItem` offset |
|---|---|---|---|
| ctors (`JobsMenuButton` x3, `MenuButton`, `MenuPanel`, `JobsMenuScrollBar`, `JobsMenuHolizontalBar`, `JobsMenuSlidePad`, `JobsMenuMoveButton`, `JobsMenuMemberInfoItem`, `PurchaseItemCell`), `JobsMenuListControl::Create`-time rect copy | before `AddItem` | initial x,y (absolute) | kept (offset added after) |
| `JobsMenuItemListControl::SetSize` / `JobsMenuListControl::SetSize` | `0x3f56e8` / `0x3f3ea8` | absolute x,y,w,h | **overwrites**, but every caller calls it **before** `AddItem` (V: `BattleSceneInit`, `InitMenuItemCtrl` x4, `UpdateSaveInfoWidget`, `PurchaseScene::Exec`; call order checked in the disassembly) |
| `JobsMenuButton::SetParam` | `0x3abe94` | absolute x,y,w,h | no caller found (no `bl`/`b`, no PLT caller; I: dead) |
| **`BattleClass::BattleMain`** | stores at `0x384304` and `0x384840` | **absolute x of the bottom-right battle panel** (the 160x109 list built in `BattleSceneInit`, widget `+0x6e38`, item `+0x6e40`): toggles between **586.0 (closed, only a 54 px handle on screen) and 480.0 (open, right edge = 640)** on a tap/drag, state in the list `+0xa8` = 8 / 10 | **overwrites the offset**: add `+dx` to both constants (`0x44128000` = 586.0, `0x43f00000` = 480.0, `mov`/`movk` at `0x384288`, `0x3842d4`, `0x3842f4`, `0x384834`) |
| everything else (`MoveSlide`, `MoveWidget`, `ScrollTo`, `SetScroll`, `JobsMenuSlidePad::Update`, `JobsMenuListControl/ItemListControl::Update/TouchMove/SyncScroll`) | | **no write to `+0x28/+0x2c`** (below) | kept |

- **`MenuClass::MoveSlide` (`0x403140`) is not a widget animation (V).** It is the swipe between party members on the Job/Ability/Magic/Equip/Status pages. It
  writes only `MenuClass+0xbd0` (state 0..6), `+0xbd4` (page x offset), `+0xbd8` (direction +-1), `+0xbdc/+0xbe0` (touch start). `+0xbd4` is **passed as the `dx`
  argument of `DrawLayoutData(id, dx, 0)` / `DrawLayoutDataList` / `DrawMemberInfoSub`** by `DrawJob` `0x40a70c`, `DrawAbility` `0x40b7c4`, `DrawMagic` `0x40cf48`,
  `DrawEquip` `0x40db44`, `DrawStatus` `0x40e7d0` (and a `DrawBorderWindow` x in `DrawEquip`). It never touches a `MenuWidget` item; items stay put. Callers: `AbilityFunc`,
  `MagicFunc`, `EquipFunc`, `SelectMember`. Distances (V): state 3 adds `dir*0xa0` (`0x4032b0`/`0x4032dc`) until `|off| >= 0x280` (`cmp` at `0x403230`), then
  sets `off = dir*5<<7 = dir*640` (`0x403238..0x403244`), state 4 flips the sign, state 5 steps back by `0xa0` until `off == 0`. **640 here is the page width (the old page has to
  leave the 4:3 screen), not an edge; with a wide canvas use `N = 160*ceil((640+dx)/160)`** at those two places (the `cmp` and the `*5<<7`); N must be a multiple of 160 or state 5 never
  hits 0 exactly (V).
- **`JobsMenuSlidePad`** (`0x418ccc`..; the field's virtual pad, widget `+0xfbd8`, built in `FieldSceneInit` `0x3af8e4` as `(0,0,640,384)`): its drawn centre `+0xac/+0xb0` is set from
  the touch-down position in **item-local** coordinates (`TouchDown` copies `+0x58`), drawn under the item translate, and clamped in `Update` `0x419278` to x in
  `[w/2-18, 658-w/2]`, y in `[h/2-18, 402-h/2]` (w,h = size of the pad graphic, anim rect 0 of the sys animation) with **literals 658.0 and 402.0 (= 640+18, 384+18)**, not the item size. An `AddItem` offset therefore keeps the pad consistent; if M widens the
  item to `640+2dx` it must also change 658 to `658+2dx` (V: the two `fadd`/constants in `Update`; the literal is a code constant).
- Other kinetic effects (list inertia in `JobsMenuItemListControl::Update` `0x3f5f60`, `MenuClass::MoveWidget` `0x3fa9d4` scrolling of the lists, `JobsMenuScrollBar`) write
  `+0x40..+0x54` or `MenuClass+0xbe4` (scroll), never position.
- **Rule for M (V for the mechanism):** *offset `+0x28` at `AddItem` time and every slide keeps it, except the battle bottom-right panel: also add `dx` to the two constants
  (586.0 and 480.0) in `BattleMain`.* Group rule: an item and its dependents must get the same offset. `JobsMenuScrollBar` (ctor takes the list item pointer) stores its **own**
  literal x (battle skill list: scrollbar x = 0x25a = 602, list rect `(0,56,592,216)`), so a per-item "x centre < 320 -> -dx else +dx" rule would split the list (-dx) from its
  scrollbar and Back button (+dx). Decide the offset **per widget or per owning screen**, not per item.

### B28.2 Classification of the constants for the step-4 screens (V unless I)

Legend: EDGE = screen coordinate on the 640 canvas (move/widen), SIZE = struct/table size or count, PANE = width of a fixed pane, not an edge.

- **Battle command pane (all in the right pane 498..640, B26 option B):**
  `BattleSceneInit` `0x382470`: command menu button `(0x1f2=498, 8, 0x8c=140, 0x28)` EDGE-right (right edge 638); the 160x109 panel list `SetSize(0x24a=586, 0x113=275, 0xa0, 0x6d)` EDGE-right
  (open position 480 = 640-160, see B28.1) with child buttons at local `(2,2,54,105)`, `(56,2/37/72,101,35)`; `StartBattleMenu`'s party command list = rect `(498,54,140,220)` read from a
  16-byte constant at image `0x6fbb0` (`SetBtlPlayerCommand` `0x393e9c`), with the menu button `(500,8,136,40)` and two `JobsMenuMoveButton`s (L/R page arrows, ctor args `0x1f6, 0x1c, 0x11` and `0x27a, 0x1c, 0x14`: x = 502 / 634, y = 28 by argument order, I) (EDGE-right);
  `StartBattleMenuSkill` `0x392344`: skill list rect `(0,56,592,216)` from the constant at `0x6f8c0` (EDGE-left origin, 592 wide: **a full-width panel, not the pane**), scrollbar x `0x25a=602`
  (EDGE-right), Back button `(500,8,136,40)` (EDGE-right); `0xd4`/`0xd8` there are row-height dividers (`0xd4/(rows+5)`), `0x24c` a list width divided by the column count (SIZE).
  Hit rects (`SelectTargetExec` `0x393434`, `BattleMenuMain` `0x39410c`: `(0,0,498,384)` background, `(498,274,142,110)` back) are EDGE literals as in section 5.
- **Back / Change buttons (menu screens): REFUTED by the runtime test, corrected in B29 (see B29.1).** The original text claimed these are `JobsMenuButton`s built in `InitMenuItemCtrl` `0x3f7c84` with `x,y,w,h` from `layout.dat` records. **Wrong on the class, right on the data:** their rect does come from `layout.dat` records 390..392 (ids 0x186 Back, 0x187/0x188 Change), but they are entries of the **`MenuClass` widget table** (`MenuClass+0x8a4`, 32 x 0x18 bytes: `AddWidget` 0x406578 / drawn by `DrawWidget` 0x405ed8 / hit-tested by `MoveWidget` 0x3fa9d4), which is not the `MenuWidget`/`MenuItem` system at all. *Why the earlier reading went wrong:* (a) `InitMenuItemCtrl` really does contain `GetLayoutDataParam`/`GetLayoutParam` + `JobsMenuButton` constructors, so I matched "layout record -> button" there without listing which record ids it uses; the ids it uses (`0x18d/0x18e/0x18f` = records 397..399, the Config page tabs "1 2 3") are not Back/Change, and I filed those ids under "widths and text/id numbers" instead of reading them as record ids; (b) I never searched for the string ids of "Back"/"Change" (system_message 440/448) or for the record ids 0x186-0x188, which would have led to `AddWidget`/`ResetWidget`; (c) the name "widget" (`MenuClass::AddWidget` vs `MenuWidget::AddItem`) hid a second, older widget system in the same class. The old sentence "moving them = an `AddItem` offset" is therefore false: an `AddItem` offset never reaches them. In that function `0xc0` is still `operator_new(0xc0)` = `sizeof(JobsMenuButton)`.
- **Title icon:** NOT a widget. `TitleSceneDraw` `0x3db8f4` draws `DrawImage(572, 4, 64x64)` (literal, right edge 636) and the tap test is **separate code in `GameClass::TitleScene`
  `0x3daaf0`: `572.0 < x < 640.0` and `0.0 < y < 68.0`** (touch space). Both are EDGE-right: add `+dx` to the draw x and to both x bounds (V). The title menu buttons
  (`SetTitleSceneSelectMode` `0x3e098c`) are `JobsMenuButton`s at `x = 0x1c0 = 448`, `w = 0x90 = 144` (448..592, 48 px inside the edge: not an edge anchor; they sit under the right half of the
  logo screen). The `0x27e - w` in `TitleSceneDraw` is the centred copyright bar (SIZE/centre, `0x140` = 320 is the centre).
- **World-map side panel (`SetWorldMapParam` `0x3fa330`, `DrawWorldMap` `0x40f640`):** the pane itself is `SetScissor(0,0,0x180,0x180)` = **PANE, left-anchored 384x384** (leave it; the 384.0 and 192.0 in
  `ExecWorldMap` are pane size/centre). Right panel = `DrawWindow(0x184=388, 0x2c=44, 0xfc=252, 0x124=292)` (right edge 640, EDGE-right) + two buttons `(388,2,126,40)` and `(514,2,126,40)`
  (EDGE-right, both) + the place list widget `+0xc30` (`CreateWorldMapPlaceList` `0x411810`: list + `JobsMenuScrollBar` + Back button `(0x200=512, 0x158=344, 128, 40)`). `0xc0`/`0x180` inside
  `DrawWorldMap` other than the scissor are table field offsets (`this+0xc0` etc.) and the `PaletteCtrlClass` offset (SIZE). **Anchor the whole right group (window, 2 buttons, list widget, scrollbar, back) by the same
  `+dx`** (one widget-group offset plus the window literal 0x184).
- **Field menu button (`FieldSceneInit` `0x3af8e4`, widget `+0xfbd8`):** `JobsMenuSlidePad(0,0,0x280,0x180)` = full-screen touch capture (widen to `-dx .. 640+dx` or keep 4:3, see the clamp above);
  menu button 1 at `x = 0x204 - textWidth` (or 0x1b4 = 436 when the text is narrow), y 6, `w = textWidth+16` (min 0x60); menu button 2 at `(0x21c=540, 6, 0x60=96, 0x28)` (right edge 636): EDGE-right, `+dx`.
- **`DrawLR` (`0x40f06c`, member L/R arrows):** positions derive from the **layout.dat record** passed in (`x+2` and `x+w-0x12`, centre `y+h/2-8`, via `GetLayoutDataParam(id,2/6/3/7)`); no screen
  constant, no separate hit rect (the arrows are decoration; the swipe is `MoveSlide`). They stay with their record (V). Record ids used: 0x86 (Ability), 0xd0 (Status), and the
  records of Job/Magic/Equip pages.
- **Member icon strip (`DrawPlayerIconList` `0x40fcc0` / `CalcPlayerIconTapIndex` `0x403328`):** draw x starts at `0x296 - 0x16 - n*0x2c` = `640 - 44n` and the tap rects `SetTouchRect(640-44n+44i, 0, 44, 24)`
  (`0x280` at `0x4033c0`): EDGE-right literals in two functions; anchoring = `+dx` in both.
- **Other 0x280 sites in the menu code (V):** `DrawHelpColumn` `0x405b54`, `DrawHelpPage` `0x405dc0`, `DrawWidget` `0x4060a8` are scissor widths `(0, y, 640, h)` = full-width clip (EDGE; widen only if the
  list is widened); `MenuWidget::Update` press-start test `IsPointIn(raw touch, 0, 0, 640, 384)` (constants set up before `0x413598`/`0x41359c`) means **a touch that starts in the margin never presses a widget**: widen to
  `(-dx, 0, 640+2dx, 384)` or margin buttons are dead. Item-table counts in `DrawItem`/`DrawMagic`/`DrawJob` etc. (`0xc0` as `this+0xc0` offsets) are SIZE; the `* 0x80 ... -0x180` in `DrawItemDetail` `0x409944` is position math of a 3-column grid (128 px pitch), not an edge.

### B28.3 Card minigame (scenario 7, map 350) hit test (V)

- The tap code is **`FieldClass::SetTriggerKeyPush` `0x3c26d0`**, the branch for key index 4 (touch pressed, `GetTouchInfo()+0x10`), guarded by `GameClass+0x19fe0 == 7` (scenario) and
  `FieldClass+0xdc10 == 0x15e` (= 350). Map 350 has 16 one-tile events (ids 2-17, select-boot, no script lines) on a 4x4 grid at tiles x = 9, 12, 15, 18 and y = 5, 8, 11, 14 (**96 px apart**), and the
  game logic event 1 (490 lines, range-always) runs the minigame; the cards are field charas with ids 2..17 in the chara table at `FieldClass+0xc68` (200-byte records).
- **What a tap does:** for each of the 16 cards the code computes the card's screen position and, if the touch is within the box, **moves the player chara to the tile directly below the card (position and tile fields rewritten, `CompressPosition` called) and, if the player is already on that tile, raises the OK trigger bit `0x10`**; the card's select event then runs as if the player pressed OK next to it (I for the facing part).
- **Hit test (V, `0x3c2938..0x3c29d8`):** `|touchX - cardX| < 0x1c (28)` and `|touchY - cardY| < 0x24 (36)`, where
  `touchX/Y = MtxTouchPanel::GetPosition` (the virtual touch space, section 9), and
  `cardX = trunc( trunc(W/2 + chara_x_rel) / W * 640 )`, `cardY = trunc( trunc(H/2 + chara_y_rel) / H * 384 - 26 )` with `W = FieldClass+0xc`, `H = +0x10` (the field view size, 640x384 today), `chara_x_rel` =
  chara `+0x34 + +0x54` minus the layer scroll (`+0xdba8` array, wrap-adjusted by the `0x20 * mapW` code) minus `FieldClass+0xfc14` (view offset), plus the shake offset when shaking. **The `/W*640` (`fdiv` at `0x3c2974`,
  `fmul` by `0x44200000` = 640.0 at `0x3c297c`) squeezes the card x to a 640 scale, so the card pitch becomes `96*640/W` virtual px while the 28 px radius stays**: with a touch space that is real pixels the zone
  is `W/640` times too wide in world units, as M measured. The y part divides by H = 384 and multiplies by 384 (identity while H = 384; the `-26` shifts the box up).
- **Correct fix point (V for the site, I for the exact touch space):** replace the x conversion so the card x is in the **same coordinates as `GetPosition` returns**, without the 640/W scaling:
  - if M's wide canvas keeps virtual x = 0 at the old 4:3 box (touch x spans `[-dx, 640+dx]`, WIDESCREEN section 1): `cardX = trunc(W/2 + chara_x_rel) - dx` with `dx = (W-640)/2`, i.e. `chara_x_rel + 320`
    (replace the `fdiv`+`fmul` pair at `0x3c2974/0x3c297c` by `fsub s0, s0, dx`; `s1` holds W at that point);
  - if the host instead maps touch to the full view (touch x spans `[0, W]`): `cardX = trunc(W/2 + chara_x_rel)` (just delete the pair).
  With either, a tap at 32:9 lands on the card under the finger and the radius 28 stays 28 px (the pitch stays 96). y needs nothing while H = 384. The y/x test does not depend on W otherwise.
  Other field taps (NPC select, tap-to-walk) do not use this code (B22: chara-event select uses the tile the touch falls on); nothing else in the library does `/W*640` (V: `0x3c2974` is the only
  `fdiv` by `+0xc` in that function; I that no other function does it: not scanned library-wide).
- Outside this one map the same branch just raises OK (`0x10`) on every tap (V: the `else` path); in the minigame OK is raised only when the player already stands below the tapped card.

### B28.4 Still open after B28

- The exact "when does view mode 3D start" runtime order (event 261 runs on entry: I); `+0xdc30` and `+0xdc32` meaning.
- `GameClass+0x17584` in `DialogDraw` (from section 11) not looked at again.
- Not run in game: all B28 claims are static plus pack data.

## B29 (12-07, for Worker M): who draws and hit-tests Back / Change; the chokepoint

> Orchestrator check 12-08 (Capstone): `AddWidget` stores id/x/y/w/h/flags at `+0x8a4/+0x8a8/+0x8ac/+0x8b0/+0x8b4/+0x8b8` (x = `str w22,[x8,#0x8a8]` at 0x406624). `MoveWidget` walks the same 0x18-byte table (base `+0x8b8`, loads at -0x14..-4) and compares touch x against x..x+w and touch y against y..y+h (fcmp at 0x3faabc/0x3faad8/0x3faaf0...): static I item 1 is **V**; draw and hit test read the same x.

V = read in the decompile/disassembly or in `layout.dat`, I = inferred. Addresses are image offsets. Static only, nothing run.

### B29.1 The mechanism: the `MenuClass` widget table (V)

There are **two unrelated "widget" systems** in `MenuClass`; Back/Change belong to the older one.

| | `MenuWidget` / `MenuItem` (B28.1) | **`MenuClass` widget table (B29)** |
|---|---|---|
| storage | heap items, `MenuClass+0xc10/0xc18/0xc20` | **inline array `MenuClass+0x8a4`: 32 entries x 0x18 bytes** `{id, x, y, w, h, flags}` (ints, `+0x8a4 +0x8a8 +0x8ac +0x8b0 +0x8b4 +0x8b8`) |
| add | `MenuWidget::AddItem` 0x413988 | **`MenuClass::AddWidget(id, flags)` 0x406578**: reads the `layout.dat` record `id` with `GetLayoutDataParam(id, 2/3/6/7)` = **x, y, w, h** and stores them (stores at `0x406620..0x406634`, x is the `str` at `0x406624`). Overload `AddWidget(id,x,y,w,h,flags)` 0x411644 takes literals. `ResetWidget` also writes entries directly for list rows (flag 8) and shop cells |
| draw | `MenuWidget::Draw` | **`MenuClass::DrawWidget` 0x405ed8**, called by `DrawMainMenu`, `DrawJob`, `DrawAbility`, `DrawItem`, `DrawMagic`, `DrawEquip`, `DrawStatus`, `DrawConfig`, `DrawShopBg`, `DrawNameInput`, `DrawHelpColumn`, `DrawHelpPage`, and the save scene (`GameClass::DrawSaveSlotList` 0x3ee314, `DrawSaveSlotInfo` 0x3ee738, which call it on the `MenuClass` embedded at `GameClass+0x34460`) |
| hit test | `MenuWidget::Update` | **`MenuClass::MoveWidget` 0x3fa9d4**, called by `MenuFunc` 0x3fa684 every frame in state 1 (before the per-page `*Func`) and by `GameClass::SaveSceneExec` 0x3d9d1c |

- Flags (`+0x8b8`, read in `DrawWidget`/`MoveWidget`): bit0 = draw the label, bit1 = draw as a button (`DrawButton` -> `DrawWindowFrame` style 0x2c selected / 0x24), bit2 = greyed, bit3 = scrolling list row (y shifted by the list scroll). Back/Change use 3 (label + button) or 7 (greyed).
- Back (`0x186`, record 390, label string 440): the entry's icon (icon 1, drawn at x+0x10) plus the label centred at `x + (w/2)`; Yes `0x142` / No `0x143` use icons 2 / 3 the same way.
- **The draw is one `DrawButton(x, y, w, h)` from the table entry; the hit test is the same four ints** (V).

**Draw function (question 1), per page.** Always `DrawWidget`; never `DrawLayoutData` (records 390..392 are never passed to it: V by searching all callers for ids 0x186..0x18c, they appear only in `ResetWidget`, `AddWidget` callers, `ShopItemDetailFunc`, `InitSaveScene`, `UpdateSaveSceneMode`) and never a literal `DrawImage`/`DrawWindow`. The rect comes from `layout.dat` **records**, not literals:

| id (record) | string (en) | rect `x,y,w,h` | right edge |
|---|---|---|---|
| 0x186 (390) Back | Back | 480, 341, 152, 40 | 632 |
| 0x187 (391) / 0x188 (392) Change | Change | 8, 341, 152, 40 | left, x = 8 |
| 0x189 (393) | Change jobs | 476, 228, 160, 40 | 636 |
| 0x18a (394) | Row (string 457) | 8, 341, 152, 40 | left |
| 0x18b (395) / 0x18c (396) / 0x190 (400) | Details / Equipment / Ability | 8 / 244 / 8, 341, 152, 40 | |
| 0x191 (401) | Delete | 8, 341, 152, 40 | left |
| 0x93 / 0x94 / 0x95 / 0xa8 / 0xa9 | Use / Organize / Discard / Optimize / Remove all | 8 / 324 / 164 / 168 / 324, 341, 152, 40 | |
| 0x142 / 0x143 | Yes / No | 480, 162 / 219, 152, 40 | 632 |
| 0x170, 0x163, 0x195 | Accept | (40,280,192) / (400,240,128) / (206,268,400) | |
| 0x162 | Reset to default | 16, 100, 298, 40 | |
| 0x193 / 0x194 | + / - | 552, 128 / 180, 56, 40 | 608 |

**Which pages add which entries** (V, `ResetWidget` 0x3fae04 switch on `MenuClass+0x10`, sub-state `+0x40`; "Back" = `0x186`, flags 3, or 7 where noted):

- **Main menu (mode 0)**: Change `0x187` and Back `0x186`, both added in every sub-state; plus hit-only cells `0x33..0x3c` (flags 0, no draw) in state 0. Drawn by `DrawMainMenu` -> `DrawWidget`.
- **Job (1)**: state 0 tabs `0x45/0x46` (flags 0) + Back; state 2: "Change jobs" `0x189`, and Change `0x188` when the member has more than one job; Back always (fall-through at the end of `ResetWidget`).
- **Ability (2)**: `0x18a` + Back. **Magic (4)**: Back. **Equip (5)**: `0x18a`, Optimize `0xa8`, Remove-all `0xa9` (flags 3, or 7 in state != 1) + Back. **Status (6)**: Change `0x188` when `MenuClass+0x3ec != 0`, else `0x190`; + Back.
- **Item (3)**: states 0/1: Use `0x93`, Discard `0x95`, Organize `0x94` + Back; state 6: Accept `0x170` + Back; state 0xc: Organize (flags 3 or 7) + Back with flags 7.
- **Formation (7)**: only Back (the two party lists are `MenuWidget` items at `+0xc10`). **Config (8)**: only Back in the table; the page tabs "1 2 3" are the three `JobsMenuButton`s in `InitMenuItemCtrl(2)` built from records 397..399 = ids `0x18d/0x18e/0x18f` (rect x = 8, 80, 152, y 341, w 64): **these are `MenuWidget` items** (anchored by an `AddItem` offset, left).
- **Help (0xb)**: Back + list rows `20000+i` (flag 8). **Shop (0xd)**: Details `0x18b` + Equipment `0x18c` (state 0, conditional), `+`/`-` `0x193/0x194` (states 2, 7; shifted by -0x60 when state != 2), Accept `0x195`, rows `20000+i`; Back at the end. **Name input (0xf)**: Reset `0x162` + Accept `0x163`, no Back. **Suspend (9)** and the default: no table entries. **World map (0x10)**: no table entries; its Back is the `MenuWidget` list button of B28.2.
- **Save / load scene** (`InitSaveScene` 0x3ec934, `UpdateSaveSceneMode` 0x3ecc00, on the same `MenuClass` at `GameClass+0x34460`): Back `0x186` (flags 3, or 7 in one state), Yes `0x142` / No `0x143`, Delete `0x191`, and the four save rows `20000, 0x4e21..0x4e23` with **literal** `(x, y, 0x250 = 592, 0x58 = 88)` via the 6-arg `AddWidget` (x = the same variable as the row drawing, so row draw and hit move together).

### B29.2 Hit test (question 2, V)

`MoveWidget` (0x3fa9d4): on touch-down (`GetTouchInfo()+6 != 0`) it takes `MtxTouchPanel::GetPosition` (virtual 640x384 touch space, B26 section 9: the same space `DrawWidget` draws in, since both use the table ints directly with no transform) and walks the 32 entries, accepting the first with
`x <= tx < x + w` and `y <= ty < y + h` (list rows add the scroll offset to y). No other range clip (V: no `IsPointIn(0,0,640,384)` here, unlike `MenuWidget::Update`), so **a touch with `tx < 0` or `tx >= 640` can hit an entry whose rect lies outside 0..640** (the y compare is Ghidra-garbled through `s1`: I that it is `y <= ty < y+h`, orchestrator can confirm with Capstone). Result: `+0xba4` = id while held, `+0xba8` = id on release (set only if the finger went down and up on the same entry), `+0xbb0` = id after ~10 frames held; each page `*Func` compares `+0xba8` to the ids (e.g. `JobFunc` `0x3fcc5c` `== 0x186`, `ItemFunc`, `MenuSelectFunc` `0x3fc4e8` `0x186/0x187`). The **scrollbar drag zone** is a second rect in `MoveWidget`: it re-reads record `+0xbec` (the list's window record) with `GetLayoutDataParam(rec,2/6/3/7)` and tests `x+w-0x30 <= tx < x+w`, `y <= ty < y+h` (V); `DrawWidget` draws that bar at `x+w-0x28` from the same record.

### B29.3 The chokepoint (question 3)

**Yes, for Back / Change / Yes / No / Delete / Accept / Details / the bottom buttons: one function.** Because draw (`DrawWidget`), hit test (`MoveWidget`) and every consumer read the table entry's `+0x8a8` and nothing recomputes x from the record afterwards (V: no other reader of `+0x8a8`; the only other users of those ints are the table stores), **changing the x that `AddWidget` stores moves the draw, the label, the icon and the hit rect together, on every page** (V).

- **Hook A (code, one place for all `layout.dat`-driven buttons):** `MenuClass::AddWidget(id, flags)` at `0x406578`: the `str w22, [x8,#0x8a8]` at **`0x406624`** (w22 = x from `GetLayoutDataParam(id,2)`). Add `+dx` for a right-anchored entry (centre `x + w/2 > 320`, e.g. Back `0x186` at 480, Yes/No, `0x189`, `0x193/0x194`) and `-dx` for a left one (centre < 320: Change at 8, Row, Delete, Use, Details); leave centred ones (centre = 320) alone. Decide by the centre of the record, by id set, or per page. The same edit in the 6-arg overload `0x411644` is **not** wanted for the save rows (full-width 592 px rows stay in the 4:3 pane with their backing windows).
- **Hook B (data, no code):** edit the in-memory `layout.dat` table (`GameClass+0x4de60`, filled in `LoadBootData` 0x3dd110) or the file: records 390, 391, 392, 393, 394, 395, 396, 400, 401 and the others in the table above. Safe for these records because `DrawLayoutData` never draws them; **not** safe for records that `DrawLayoutData` also draws (window/text records such as 0x86, 0x9a, 0xa4, 0xd0, which are full-width pane windows x = 0, w = 640 and would move with the shift). B is the smaller change if only the buttons move.
- Not covered by A/B (the direct writers in `ResetWidget`: list rows, shop `+/-` cells): their x also derives from window records (`+2`), they are 592/544-wide rows **inside** the 4:3 panes, and should stay put with their panes.

**Design caveat for M (I, the placement policy, not the mechanism):** the bottom button row is one strip of buttons spanning the 4:3 pane (Item page: Use x=8, Discard 164, Organize 324, Back 480, each 152 wide with 4 px gaps, y 341). If only Back / Change are pushed to the edges the strip splits and the panel windows behind it (`DrawLayoutData` type 3 records, e.g. 0..640 x 336..384) stay 4:3. Either (1) keep the 4:3 centred pane and do nothing to the buttons (zero risk, consistent), or (2) shift left items by `-dx`, right items by `+dx` and widen/clone the bottom bar window to the edges (the `DrawMenuBG`/`DrawWindow` bleed of B26 already supplies the backing for the margins).

### B29.4 Other screen-edge items (question 4)

| Item | Code | Anchored | Draw / hit |
|---|---|---|---|
| Member L/R arrows | `DrawLR` 0x40f06c, ids 0x41 (Job), 0x86 (Ability), 0x9a (Magic), 0xa4 (Equip), 0xd0 (Status) | **left arrow at record x + 2, right arrow at record x + w - 0x12**; those records are x = 0, w = 640 pane windows, so left arrow at the left edge, right arrow at the right edge (V) | draw only (`DrawIcon`); no hit rect (V: `SelectMember` 0x402b8c reads keys `0x82/0x208`, the icon strip taps and `MoveSlide`); only drawn when the party has 2+ members. They move with `DrawLayoutData`'s record and with the pane-window `dx` |
| Member icon strip | `DrawPlayerIconList` 0x40fcc0, `CalcPlayerIconTapIndex` 0x403328 | right: x = 640 - 44n (B28.2) | literal in two functions |
| List scrollbars | `DrawWidget` (draw), `MoveWidget` (drag zone) | right edge of the list record: bar at `x+w-0x28`, zone `x+w-0x30..x+w` | both read the **record** (not the table), so they follow a record edit (Hook B) but not Hook A |
| Config page tabs 1/2/3 | `InitMenuItemCtrl(2)` ids 0x18d..0x18f, records 397..399 | left (x = 8..216) | `MenuWidget` items (`AddItem` offset), unlike Back |
| Page arrows / help button | none in the menu code (V by search: the menu pages have no arrow buttons; the arrow icons are `DrawLR`) | | the Help page (mode 0xb) is entered from a command, not from a screen-edge button (I: not traced) |
| Battle L/R page arrows | `JobsMenuMoveButton` literals, B28.2 | right pane | unchanged from B28.2 |

### B29.5 Claims still marked I

Static (the orchestrator can check):
1. `y <= ty < y+h` in `MoveWidget` (Ghidra hides the y operand in `s1`; confirm in the disassembly).
2. That no other reader of table `+0x8a8` exists. Checked: decompile grep (all functions) and an `llvm-objdump` scan of `[.., #0x8a4..0x8b8]` over the whole `.text`: hits only in `ResetWidget` (78), the two `AddWidget` overloads (6 + 6), and unrelated `FieldClass`/`BattleClass` fields of the same offset. `DrawWidget`/`MoveWidget`/`InitWidget` build the address with an `add` first, so the scan cannot see them; they are known from the decompile. A scan for `add`-then-load patterns was not done.
3. Per-page entry lists in B29.1 follow the fall-through of `ResetWidget`'s `switch`; sub-state conditions (`+0x40`, `+0x3ec`, `+0x301`) were read but not enumerated for every value.
4. "Row" (string 457) is on Ability/Equip pages: read from the `0x18a` call at the end of cases 2 and 5; the label text is the English table entry, the actual meaning is unverified.
5. Help page entered from a command (not a screen-edge button).
6. The save-scene Back/Yes/No ids and flags (`UpdateSaveSceneMode`) were read only to the extent shown above.

Runtime (M checks in game):
1. A tap on the right margin / left margin of a 4:3-centred canvas reaches `MoveWidget` at all (virtual `tx` outside 0..640 is delivered, not clipped by the host touch layer).
2. After Hook A or B, the Back and Change hit rect follows the drawn button on the main menu, Item, Job, Status, Config, Help, save/load and shop pages.
3. The bottom strip and its window look right with the chosen policy (B29.3 caveat).
4. The save-scene rows stay hit-testable at their drawn position (6-arg `AddWidget` left alone).

### Status 12-07 night (worker M): B28 runtime results
Step 4 (ad0516f) verified in game: B28 item 1 V (FieldClass+0xaf0 = 1 on s7 map 800, 0 on map 500 and s7 map 350), item 2 V (card hit zone follows the drawn card, +24 hits / +30 misses, 16:9 / 21:9 / 32:9 and RP5), item 4 V (slide pad tracked into both margins). B29 hook A still to do: only AddWidget entries with flags & 3 != 0 may move; Use / Discard (0x93 / 0x95, flags 0) are drawn by DrawItem through DrawLayoutData / DrawBorderWindow and need their draw moved too. See docs/handoffs/M-WORKER-gen14.md.

B29 status 12-07 night: hook A implemented at 0x406624 (flags & 3 only, centre rule). Runtime items 1 and 4-of-main pages V headless (margin taps reach MoveWidget; hit rect follows Back/Change on main, Item, Job, Status, Config); Help/save/shop/save rows, window host and RP5 not run; Use/Discard left at 4:3 so the Item strip is split at wide aspects.

## B30 (12-07, for Worker M): flags==0 cells, the Item-page draw sites, the single hook

> Orchestrator check 12-08 (layout.dat records via `tools/datafiles/ffddump.py` layout, x = BE s16 at record+3):
> edge test `x <= 8` / `x + w >= 624` gives LEFT: Change 0x187/0x188, Row 0x18a, Details 0x18b, Delete 0x191, 0x190, Use 0x93, Config tab 1 0x18d (a MenuWidget item, not AddWidget), 0x192 (x 2, w 142, h 250: a pane, not a button);
> RIGHT: Back 0x186, Change jobs 0x189 (476..636, y 228), Yes/No 0x142/0x143 (480..632: in the quick-save dialog, so NOT an edge button), main-menu grid right column 0x34..0x3c even (508..638; left column 0x33.. at 378..508), Job tabs 0x45/0x46 (397..638);
> neither: Discard 0x95 (164), Organize 0x94 (324), Optimize 0xa8 (168), Remove all 0xa9 (324), Equipment 0x18c (244), shop +/- 0x193/0x194 (552..608), Accept 0x195 (206..606) / 0x163 (400..528) / 0x170 (40..232), Reset 0x162 (16..314).
> So the edge-only rule holds for Back/Change/Details/Delete and keeps shop and Accept/Reset buttons in place, but needs explicit exclusions for Yes/No (dialog) and must move the main-menu grid as a whole (both columns), not per cell.

V = read in the decompile or Capstone/objdump (`llvm-objdump` of the whole `.so`, scan of every `bl` to `DrawLayoutData` / `GetLayoutDataParam` / `DrawLayoutDataList` with the id register traced back to a `mov`/`add` immediate), I = inferred. Addresses are image offsets. Static only.

### B30.1 `DrawWidget` flag bits (V, refines B29.1)

Read from `DrawWidget` 0x405ed8, per table entry (id at +0x8a4, flags at +0x8b8):

| bit | meaning | V |
|---|---|---|
| 0 (1) | draw the label string of record `id` at `x + w/2, y + h/2` (icon first for ids 0x186 / 0x143 / 0x142), independent of bit 1 | V |
| 1 (2) | draw the frame as `DrawButton(x,y,w,h)`; the pressed-state highlight is part of `DrawButton` | V |
| 2 (4) | greyed: grey tint on the label, and the button is not drawn "selected" | V |
| 3 (8) | scrolling list row: y shifted by the list scroll, scissored to the list window | V |

- **Confirmed with a correction.** An entry with bit 1 clear draws **no frame and no label** unless bit 0 is set. `(flags & 3) == 0` therefore draws no button visual (V). **But**, when bit 1 is clear and the entry's id equals the held id (`+0xba4`), `DrawWidget` fills a two-tone `FillRect` over the entry's table rect `(x, y, w, h/2)` + `(x, y+h/2, w, h-h/2)` (V). So flags 0 and flags 8 entries draw a press highlight from the table rect, which moves with the table x. Nothing else about them is drawn.
- Flag values in use (V, all `AddWidget`/direct writers in `ResetWidget`, `UpdateSaveSceneMode`, `InitSaveScene`): 0, 2, 3, 7, 8. Flags 2 is a frame with no label: Item state 6 (use-on-member screen) writes 10 cells of 56x40 at x = 0x198 (408) and 0x220 (544), flags 2, `y = 0x59 + 50*i` (`DAT_0016f440` = 56, 40: V). Their labels are drawn elsewhere; they sit inside the 4:3 pane, treat as pane-internal (I that the labels are in `DrawItem` state 6).
- **Which AddWidget calls have flags 0 (V):** main menu `0x33..0x3c` (state 0), Job tabs `0x45` / `0x46` (state 0), Item `0x93` / `0x95` (states 0 and 1). Nothing else in `ResetWidget` or the save scene passes 0 to `AddWidget(id, flags)`.
- Item `0x94` Organize is **not** flags 0: flags 3 in states 0 / 1 / 0xc, flags 7 (greyed) in states 3 / 4 (V, `ResetWidget` Item case). `DrawWidget` draws its frame and label; `DrawItem` only reads its record for the cursor (B30.2). `0xa8` / `0xa9` (Equip) are flags 3 / 7: drawn only by `DrawWidget`, no `DrawLayoutData`/`GetLayoutDataParam` reader outside `ResetWidget` (V by the scan).

### B30.2 Draw sites of the flags==0 buttons (V)

All of them draw the same way: **label** = `DrawLayoutData(id,0,0)` (a type-1 text record, anchor flags 0x12 = centred in x and y of the record rect), **frame** = `DrawBorderWindow(gfx, x, y, w, h, 0xff, 0, 0, false)` with `x,y,w,h` = `GetLayoutDataParam(id, 2 / 3 / 6 / 7)` (V: the `GetLayoutDataParam` results go straight into `w2..w5` of the `DrawBorderWindow` call, no literals, no offsets), **cursor** = `DrawCursor` with the x/y of the record (+ half height). `DrawWidget` draws only the press highlight.

Item page, `DrawItem` 0x40c080, drawn when state `+0x40` is in `{0,1,2,3,4,0xc,0xd}` (mask 0x301f; note Use/Discard are **drawn** in states 2/3/4/0xd too although they have hit entries only in 0/1: V). The decompile shows 12 + 4 sites:

| address | call | id | draws |
|---|---|---|---|
| 0x40c1b4 | `DrawLayoutData` | 0x93 Use | label "Use" |
| 0x40c1cc | `DrawLayoutData` | 0x95 Discard | label "Discard" |
| 0x40c1e0, 0x40c1f8, 0x40c210, 0x40c228 | `GetLayoutDataParam` params 2,3,6,7 | 0x93 | rect for the frame |
| 0x40c268 | `DrawBorderWindow` | 0x93 | Use frame |
| 0x40c27c, 0x40c294, 0x40c2ac, 0x40c2c4 | `GetLayoutDataParam` 2,3,6,7 | 0x95 | rect |
| 0x40c2f8 | `DrawBorderWindow` | 0x95 | Discard frame |
| 0x40c310, 0x40c32c, 0x40c348 | `GetLayoutDataParam` 2, 3, 7 | `0x93 + [this+0x2bc]` (0x93 Use / 0x94 Organize / 0x95 Discard) | cursor x, y, height |
| 0x40c390 | `DrawCursor` | same | hand cursor at record x, `y + h/2 - 0x10` |

- There is **no icon** on these buttons (V: `DrawItem` draws no `DrawIcon` for them; the icons 1/2/3 in `DrawWidget` are only for ids 0x186 / 0x142 / 0x143). Organize 0x94 is the odd one: frame and label via `DrawWidget` (table x), cursor via the record (`0x40c310..0x40c390`). If a hook shifts the table x of 0x94 (hook A) but not the record, **the Organize cursor stays 4:3** (V by the code path).
- Sites outside `DrawItem` that read records 0x93 / 0x94 / 0x95 / 0xa8 / 0xa9: none (V: scan of all `GetLayoutDataParam` / `DrawLayoutData` / `DrawLayoutDataList` calls with those immediates, and of every `add w,w,#0x93..0x95/0xa8/0xa9`; the only hits are `DrawItem` and `AddWidget`'s own record read).

The same pattern for the other two flags==0 families (V):

| family | draw sites | cursor | hit entry |
|---|---|---|---|
| Main menu cells, ids `0x33..0x3c` (rects x 378 / 508, w 130, h 55, y 2..222; labels Job, Ability, Item, Magic, Equipment, Status, Row, Config, Quick Save, Save) | `DrawMainMenu` 0x409e80, two loops over `i = 0..9` with `id = i + 0x33`: branch 1 `DrawLayoutData` 0x40a02c + `DrawBorderWindow` 0x40a0bc (that branch is scissored to record 0x2d), branch 2 `DrawLayoutData` 0x40a398 + `DrawBorderWindow` 0x40a428 | `0x40a678 / 0x40a694 / 0x40a6b0` read record `0x33 + [this+0x20]`, `DrawCursor` 0x40a708, x = record x - 8 | `AddWidget(0x33..0x3c, 0)` in state 0 |
| Job tabs `0x45` Change jobs / `0x46` Max JLV up (x 397, w 241, h 48, y 163 / 211), state 0 only | `DrawJob` 0x40a70c: `GetLayoutDataParam` 0x40b5b8..0x40b69c, `DrawBorderWindow` 0x40b640 / 0x40b6d0, `DrawLayoutDataList(0x45,0x46,0,0)` 0x40b710 | `0x40b728 / 0x40b744 / 0x40b760` read record `0x45 + [this+0x24]`, `DrawCursor` 0x40b794 | `AddWidget(0x45,0)`, `AddWidget(0x46,0)` |
| Item Use / Discard | table above | table above | `AddWidget(0x93,0)`, `AddWidget(0x95,0)` |

### B30.3 The chokepoint (question 2)

**(a) `DrawLayoutData` side (V).** The real symbol is `DrawLayoutData(GameClass*, MtxGraphics3D*, int id, int dx, int dy)`; the 3-int overload `DrawLayoutData(id,dx,dy)` at 0x3e8bb4 loads the gfx pointer from `this+0x172f8` and tail-calls the 5-arg version with `w2 = id, w3 = dx, w4 = dy` (V, Capstone). So **the record id is in `w2` at entry of 0x3e82a0** and `dx` is added to the record x at `0x3e8334` (`add w19, w15, w3`) before the centre / right anchor adjust (V). This draws exactly records 0x93 / 0x95 (and the loop ids 0x33..0x3c, `DrawLayoutDataList` 0x45..0x46: `DrawLayoutDataList` 0x3e8bd4 calls the 5-arg function at 0x3e8c20, V). **But it only draws the label.** The frame, the cursor and the hit rect come from `GetLayoutDataParam`, so (a) alone splits label from frame.

**(b) `DrawBorderWindow` side (V).** Not literals: the frame rect is `GetLayoutDataParam(id, 2/3/6/7)`, the same record fields as the label and the hit entry (`AddWidget` reads them with the same calls). `DrawBorderWindow` has no dx argument and is called from many unrelated places, so a hook inside it cannot be keyed on the button (no id there).

**(c) The single place: the record x itself (V that everything reads it; I that patching is safe, see B30.5).** For these buttons draw label (`DrawLayoutData` reads table bytes at `record + 5..6`), frame / cursor (`GetLayoutDataParam` param 2 reads the same bytes: V at 0x3e8c44, the `ldrsb/ldrb` pair at record offsets +5/+6 of `14*id` from the table base), and the hit entry (`AddWidget` calls `GetLayoutDataParam`) all read the **same big-endian s16 at `table + 14*id + 5`** (table = `GameClass+0x4de60`, count BE u16 at +0, records 14 bytes from +2; matches `layout.dat` layout in DATAFILES.md). Adding the shift to that one s16 for the id set moves label, frame, cursor, `DrawWidget` press highlight, and the hit rect together, on every page, with no per-call-site edit.

**Recommendation: Hook B (patch the in-memory layout records) for the flags==0 families and Organize; keep hook A for the rest.**
- Patch set (right, +dx): `0x33..0x3c` (centres 443 / 573), `0x45` / `0x46` (centre 517), `0x94` Organize (centre 400). Patch set (left, -dx): `0x93` Use (centre 84), `0x95` Discard (centre 240). (Centre from the record rect; matches M's rule: centre < 320 left, > 320 right. 320 itself none.)
- **Avoid a double shift:** hook A at 0x406624 reads x through `GetLayoutDataParam`, so after the patch it would move these entries again. A must skip these ids (id set above), or equivalently M's `flags & 3` filter already skips 0x33..0x3c / 0x45 / 0x46 / 0x93 / 0x95 but **not 0x94** (flags 3 / 7): add 0x94 to A's skip list.
- Apply the patch from a pristine copy each time the aspect changes (the table is filled once in `LoadBootData` 0x3dd110; re-applying `+dx` on top of a previous patch would accumulate).
- If M prefers hooks over data: the equivalent is one function `layout_dx(id)` called from (i) the return of `GetLayoutDataParam` param 2 (0x3e8c44, covers `AddWidget`, frames, cursors) and (ii) `DrawLayoutData` at 0x3e8334 (labels). Do not also keep A for these ids. (Record patch is simpler and cheaper; same result.)

### B30.4 Other pages with flags 0 cells or draws that bypass the table (question 3)

Full list of flags 0 entries (V = every `0x8b8) = 0` / `AddWidget(..,0)` site in `ResetWidget`):

| page | ids | flags 0 cell | x anchor | side | note |
|---|---|---|---|---|---|
| Main menu | 0x33..0x3c | text command cells | records x 378 / 508 | **right** (+dx) | B30.2 |
| Job state 0 | 0x45, 0x46 | tabs | record x 397 (w 241) | **right** (+dx) | B30.2 |
| Item states 0/1 | 0x93, 0x95 | Use, Discard | record x 8 / 164 | **left** (-dx) | B30.2 |
| Job state 1 | 20000 + i (i < member/job count) | grid cells | literals in `ResetWidget`: x = `(i&3)*0x7f+0x42`, y = `(i>>2)*0x39+0xa2` (i < 8), else x = `i*0x7f-0x3f6`, y = 0x114 | pane-internal (x 66..~595) | draw by `DrawJob` from its own literals (I: not traced); not screen-edge buttons, leave with the 4:3 pane |
| Equip states 1/2 | 10000, 0x2711..0x2714 | the 5 equipment slot cells | x = record 0xa2 x + 0x5a, y = rec y + 2 + {0,0x2c,0x58,0x84,0xb0}, 220 x 44 | pane-internal (left pane, x 0..312) | slot rows are inside window 0xa2 (x 0, w 312); they move only if that window record moves (I that `DrawEquip` positions the rows from record 0xa2 too: the scan shows `DrawEquip` reading 0xa2 at 0x40dbf0 / 0x40dd54) |
| Shop (0xd), states 6 / 0 | 10000, 0x2711 | Buy / Sell tabs | x = record 0x151 x + 2 and + 0xe9, w 231 | pane-internal; Sell tab ends at x = 640 | `DrawShop` / `DrawShopBg` / `DrawShopTopCursor` read record 0x151 (0x407d0c, 0x407f00, 0x4080cc, 0x4084b4) |
| Item state 6 | 20000 + 2i, 0x4e21 + 2i | flags **2** (frame only) | x = 408 / 544 literal | pane-internal | not flags 0 but frame-without-label |
| All list pages, save scene | 20000 + i | flags 8 rows | literals / list records | pane-internal; save rows follow the row x variable | B29.1 |

- **Config:** no flags 0 entries; Back is the only table entry (flags 3), the 1 / 2 / 3 tabs are `MenuWidget` items (B29). **Save / load scene:** Back, Yes, No, Delete, rows: flags 3 / 7 / 8 only, no flags 0 (V from `InitSaveScene`, `UpdateSaveSceneMode`). **Equip** bottom buttons (`0x18a`, `0xa8`, `0xa9`) and **Status** / **Formation** / **Magic** / **Ability** / **Help** buttons are flags 3 / 7 and drawn solely by `DrawWidget`: hook A covers them. **Name input** `0x162` / `0x163` flags 3. **Shop** `0x18b` / `0x18c` / `0x193..0x195` flags 3 (the `+/-` cells are built by the direct writer with flags 3 and `x - 0x60` when state != 2, V).
- Cursor sites that read **records** (not the table) for left/right bottom-edge buttons: only the three in B30.2 (main menu `+0x33`, Job `+0x45`, Item `+0x93`). Every other `GetLayoutDataParam` caller with a computed id in `MenuClass` is `[this+0xbec]` (the list window record, scrollbars / `DrawScrollCursor`) (V: `scan2` of all computed-id sites in `MenuClass`). The B19 key cursor for Back / Change / Optimize etc. is not drawn from their records (I: not traced; M checks visually that the hand cursor on those pages follows the shifted button).

### B30.5 Claims marked I

Static (the orchestrator can check):
1. `0x40c1a4..0x40c390` plus the Item cursor are the only readers of records 0x93..0x95 outside `AddWidget` (scan covers immediates and `add #0x93`; a register-computed id built another way, e.g. `ldr`+`add` from a table, would be missed). Same for 0x33..0x3c / 0x45..0x46.
2. `DrawEquip` positions slot rows from record 0xa2 and the shop tabs from 0x151 (read as `GetLayoutDataParam` calls, not traced to the draw call).
3. Item state 6 flags 2 cells have their labels in `DrawItem` (not traced).
4. Job state 1 grid cells are drawn from the same literals (not traced).
5. Hook B touches only these buttons: no other caller reads these record ids with a non-literal register (see 1) and no other code uses the record x as a hit or clip reference (e.g. `SetScissor` with record 0x2d is a different id).
6. The Equip / other page key cursors do not read button records (the scan found none, but the keypad `DrawCursor` code on Back / Change was not traced).

Runtime (M checks):
1. After hook B, Use / Discard / Organize frame, label, hand cursor and the touch rect agree on the Item page in states 0, 1, 2, 3, 4, 0xc (Use/Discard are drawn but not hittable in 2/3/4/0xc by design).
2. Main menu: both `DrawMainMenu` loops (the scissored branch 1 and branch 2) show the right-hand command cells with their frame and cursor shifted, and branch 1's scissor (record 0x2d window) does not clip the shifted cells.
3. Job state 0 tabs 0x45 / 0x46: frame, label, cursor, hit rect consistent.
4. The press highlight (`FillRect` of a held flags 0 entry) appears over the drawn button after the shift.
5. Hook A is still correct for Organize after 0x94 moves to the skip list (no double shift on states 0 / 1 / 0xc / 3 / 4).
6. Re-applying the record patch after a window resize does not accumulate.

**B30 status (gen hash c33d5af6):** layout ids 0x24..0x31 users: DrawMainMenu (0x24 0x25-0x27 0x29 0x2a 0x2b 0x2c 0x2d 0x2f), InitMenuItemCtrl (0x2a, 0x30), DrawSaveSlotInfo (0x2a); 0x43 DrawJob only. Those ids are now patched only inside DrawMainMenu / InitMenuItemCtrl (scoped, restored on exit); 0x93, 0x33..0x3c, 0x43, 0x45, 0x46 stay a per-frame patch. 0x2a is not patched at all.

Orchestrator static check 12-08: ids 0x33..0x3c reach the layout accessors (DrawLayoutData*, GetLayoutDataParam, AddWidget, LayoutDataSet) only from DrawMainMenu's add #0x33 loops and MenuClass::ResetWidget, so the global patch of those records is safe (V; register-loaded ids outside those patterns not ruled out).

B29/B30 desktop status 12-08: 21:9 and fit 32:9 hit tests V on all menu pages listed above (save/load list and slot info unaffected: 0x2a unpatched; Yes/No stay with their dialog), window-host mouse V at 16:9. Resize with live widgets was REFUTED and fixed: AddItem-anchored items and AddWidget table entries are now re-anchored from their base x whenever dx changes (enhance.c, registries validated against freed memory; gen hash unchanged). RP5 touch/refdiff still open.

## Battle target select at the screen edges (12-09, owner rule, both versions)
On wide screens (touch mode) the target list + Back sit at the right screen edge and the side-switch pill (small toggle, bottom-left of the battlefield)
at the left screen edge, as in 1.1.3 (src/v113/enhance113.c hk_btl_target). 1.2.0: `BattleClass::InitTargetCursor` 0x396ee4 is a new ENHANCE_HOOKS entry
(tools/recomp/ffdrecomp.py, regenerated; gen hash 084550764643e62bfb96e584eeb04ab331404e2e, was ebc8c31ab5f51d92d23c48c15e1cf98459d9f6ce); in src/runtime/enhance.c it
sets `g_tgt_add` while the body runs, and the AddItem hook moves items built meanwhile: +dx, but items with x + w <= 320 (the pill, x 4) go to x - dx (anchor kind 2, re-anchored
on a window resize like the other pane items). Controller mode is untouched (the hook is skipped when ctrlui_active(): the target list is docked into the band by
ctrlui_hooks.c 0x3971e8); widescreen off is untouched (dx 0). Touch rects need no change: the Back rect (498, 274) literal is the cancel area, the list and Back use
their widget rects, which follow the item. Checks: shots in build/ts120/{before,after}/ (touch 16:9 / 21:9 changed as intended, widescreen off byte-identical;
controller-mode target select via scene.sh town500, build/ts120/cb vs ca, byte-identical at both ratios), taps on the moved list (double tap on Goblin 1 / 2 kills it) and on Back
(returns to the command menu) work at 21:9.
