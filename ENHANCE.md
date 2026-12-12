# Enhancement feasibility map (B25)

Written 2026-12-07 by worker B for Worker A, ahead of the post-release work on enhancements and a UI/graphics rework.
Addresses are image offsets; `Class+X` are byte offsets. **V** = verified in code (or measured in a headless run),
**I** = inferred. Formats of the data files and the UI/graphics assets: `DATAFILES.md` (B24, written in parallel).
Measurements: headless 1280x720 run of `build/fixtures/town500-33-33` (field) and the title, with `FFD_GL_TRACE`.
Nothing here was changed in the code; the "first step" lines are for A.

## Summary

| # | Enhancement | Host only? | Size | Main risk |
|---|---|---|---|---|
| 1 | Sharper rendering: filter choice, sharp-bilinear, supersampling, texture upscaling, other fonts | yes | S (filters, SSAA) to M (texture upscale) | none for logic; art seams |
| 2 | Widescreen | no: a few guest overrides, no logic change | M (field) to L (battle, world map, UI anchors) | touch mapping, hard-coded 640x384 |
| 3 | 60 fps or more | host-side vertex blending is unreliable; real fix needs guest-state overrides | L | desync-free but visual glitches |
| 4 | Fast-forward | yes (clock scale) | S; M for more than 2x | audio, play time |
| 5 | UI reskin | mostly host (texture swap) | S to M | layout is in code and data |
| 6 | Smoother sprite scaling, shaders, hidden options | yes | S | none |

Recommended order for A: **1 (S parts) and 4 first, then 2 (field only), then 5, then 3.** Reasons at the end.

## What the host controls today (V)

- The game calls `sizeChange(w, h)` and draws every frame with `render()`. All coordinates the game submits are in a
  **640x384 virtual screen**. `MainScene::SetViewPort` (`0x3f6680`) letterboxes it into the surface:
  scale `min(w/640, h/384)`, centred (1280x720 gives viewport 40,0,1200x720, V, trace). `MainScene::Paint` (`0x3f69bc`) then
  sets an ortho of 640x384 through `MtxGraphics3D::Set2DModeMatrix` (`0x371b98`) and draws border art (textures 7/8 left and
  right, 9/10 top and bottom) outside the viewport with the full-surface viewport (`SetFixViewPort`, `0x370d70`).
- `src/gfx/gl1.cpp` is a GLES1 tracker: it records each draw call with vertices already **transformed to clip space on the
  CPU** (`record`, mvp x GL viewport remapped into the whole target), then renders the frame in `gl1_gpu_end_frame` into an
  offscreen RGBA8 target the size of the window (`g_tw` x `g_th`), then blits it to the surface (`blit_pipe`, own shader).
  Draw commands carry pipeline key (blend, depth), texture name, a uniform slot, a vertex range and a scissor in target pixels.
  So the host already draws at output resolution (see 1) and sees one record per draw (a field frame is about 20 draws, V).
- The host has two places to change behaviour without touching generated code: gl1 (anything about drawing) and the runtime
  imports (`src/runtime/imports_libc.c`: the clock). Guest overrides use the generator's `HOST_OVERRIDES` / `HOST_REPLACE`
  (`docs/RECOMPILER.md`): a function listed there starts with a hook that may return early with `x0` set.
- Window host loop (`src/host/main_sdl.c`): vsync-paced `render()` once per presented frame, touches queued and flushed before
  it, a long-press on the border opens the settings menu (it computes the same 640x384 letterbox to find the border).

## 1. Higher internal resolution / sharper rendering

**How the game does it today.**
- Virtual 640x384, ortho (0, 640, 384, 0), z 0..1024 (`Paint`, V). Field art: tiles are 32x32 in a 512x512 tileset (draw
  with tex 512x512 and 1,464 vertices = 244 tiles per frame in town 500, V); sprites are textured quads in the same
  space. At 1280x720 the scale is 1.875, so tiles land on fractional pixels.
- Because the host projects vertices to the window, **geometry, colour fills and window frames are already rendered at output
  resolution**; only the textures are fixed. Nothing in the game depends on the output size except text and the touch ratio.
- **Text is already high resolution**: the font is rasterised per output size. `App::initFont` (`0x3adaa8`) uses
  `scale = min(vpW/640, vpH/384)`, cell `(int)(24*scale)` px, size `ratio*n*scale` (TEXT.md); the host's `src/runtime/font.c`
  (stb_truetype, Noto Sans + Noto CJK) answers `drawFont`. `checkFont` re-creates the font on every size change.
- Filters: the game sets `LINEAR` for almost everything. It sets `NEAREST` only for textures whose pixel-art flag (`MtxTexture+0x64`)
  is set **and** the field is in the 3D view (`DrawMapChips` `0x3bf1dc`, `DrawChara` `0x3c0340`: both test `FieldClass+0xaf0 == 1`)
  (V). So 2D-view maps (the town above) are bilinear at 1.875x: slightly soft tile edges; font atlas is always `NEAREST` at
  1:1 pixel mapping.
- Textures are upload-only RGBA8 or `PALETTE8_RGBA8` (expanded at upload in gl1) and `GL_ALPHA` (font); UVs are
  pixel rect / **power-of-two texture size** (`DrawImageEx`), so they are normalised and independent of the pixel size.

**What would change.**
- Filter choice: `sampler_for` (`gl1.cpp` line 437) maps the game's min/mag filters to a wgpu sampler. A global override (nearest /
  linear / sharp-bilinear) is a few lines there; sharp-bilinear needs the texel size in the shader (a `Tex` has w, h already; add it
  to the 64-byte `Uniforms`).
- Supersampling: make the offscreen target `N x` the window (`make_targets`, `g_tw`/`g_th`) and let the blit minify with linear.
  Positions are clip space and scissors are target pixels, so only `current_scissor`/`record` multiply by N. Gains edge
  antialiasing of rotated quads only; the textures do not get sharper.
- Texture upscaling: because UVs are normalised, `gl1_tex_image_2d` can substitute an upscaled copy (xBRZ-like, or packs
  loaded from disk keyed by a hash of the pixels) with the **same logical size**. The guest never reads GL textures back
  (`ReadPixels` is empty, RENDER.md) and keeps its own CPU copy (`MtxTexture+0x48`), so it is safe. Watch: atlases
  sampled with LINEAR bleed across cells; upscaled copies need the same padding rules.
- Text from a higher-resolution or different font: already host-only (replace the TTFs or the rasteriser in `font.c`). Keep Roboto
  metrics (TEXT.md) or letters shrink. The glyph quad is cut to `advance x h` of the cell, so no overhang/italic.

**Host only?** Yes (all of it). **Risks:** none for logic/saves/touch. Seams/halos with upscaled alpha atlases; cost = fill rate
for SSAA. **Size:** S (filter override, sharp-bilinear, SSAA); M (texture upscaling pipeline and cache).

**First step for A:** add a setting "Texture filter" (game default / nearest / sharp-bilinear) in `sampler_for` + shader, and
screenshot the town fixture at 1280x720 and 1920x1080 to compare. Then SSAA 2x as a second setting.

## 2. Widescreen (16:9 and wider, no pillars)

**Where the game fixes 4:3 (V unless marked).**
- `SetViewPort` (`0x3f6680`) and `App::initScreenRatio` (`0x3ad9a8`, ratios against 640/384) and `Paint`'s `Set2DModeMatrix(640, 384)`.
  79 functions contain a 640 constant, 130 contain a 384 constant (static scan). Examples: `GameClass::draw` / `SceneDraw` /
  `DrawWipe` / `DrawFar` / `DrawFade` / `DrawFlash` all `FillRect(0, 0, 640, 384)`; `DrawBtlBg` centres the battle background in
  640x384; menus, `DrawLayoutData`, `DrawTimer`, `DrawMapName`, the title, the save screens position by absolute 640x384
  coordinates; the field pad (`JobsMenuSlidePad`) is a 640x384 item.
- **The field is the exception, and it is already parametric.** `FieldClass+0xc / +0x10` are the **field view size in floats**;
  `FieldClass::Initialize` (`0x3aeae4`, last lines) sets them from the constant at image offset `0x6f458` = (640.0, 384.0)
  (read from the ELF). Everything in the field derives from them: `Set2DMode` (`0x3b5a58`), `DrawMapField` (`0x3beb1c`) and
  `MoveMainProcess` (`0x3b43c4`) load ortho(-W/2, W/2, H/2, -H/2) (the field is centre-origin, **independent of Paint's ortho**);
  `Set3DMode` (`0x3b5774`) uses aspect W/H; `GetScrollPosX/Y` (`0x3c8af0`, `0x3c8c6c`) centre the camera on W/2, H/2 and centre
  maps smaller than the view; `DrawMapChips` computes the visible tile range from W and H with 1-3 tile margins;
  `DrawChara` culls with `|x| > W`; `MoveScript` (`0x3d292c`, lines around the scroll opcodes) already writes `(W - 640)/2` offsets;
  `GetViewRangeHalfOfWidth/Height` (`0x3c391c`, `0x3c398c`), `DrawBGLayerAnime`, `DrawEncountEffect` use them too.
  The original evidently supported other view sizes.
- Culling: tiles by the range above (V); sprites by the check in `DrawChara` (V). Tile batches are `MtxPrimitive` with capacity
  `0xccc` = 3,276 vertices = **546 tiles per layer batch**, set in `FieldSceneInit` (`0x3af8e4`, four `MtxPrimitive::Init(...,0xccc)`
  calls); `Vertex3f` (`0x377890`) **silently drops** vertices past the capacity. Measured 244 tiles at 640x384 (town 500, V),
  so about 2.2x the width fits; 21:9 is fine, 32:9 needs the constant raised (patch the immediate, S).
- Screen-edge anchors, field: `DrawMainProcess` (`0x3b5124`) draws the UI in the 640x384 ortho: timer, minimap, map name,
  money window, the "Menu" button (top right), dialog and message windows, `JobsMenuSlidePad` (d-pad area).

**What would change (minimal design, field first).**
1. Pick `Vw = 384 * aspect` (keep H = 384, fov unchanged) and write it into `FieldClass+0xc` after `Initialize`
   (override or patch the constant for that one load; the 2D-menu code reads other constants, not this one).
2. Draw the field pass in a **wider GL viewport** than the 640x384 letterbox: the field sets its own ortho, so only the viewport
   must grow. A `SetViewPort` override can return the full surface for the field pass (`DrawMapField`) and restore the centred
   640x384 viewport before the UI draws (`DrawMainProcess` and everything after). With that split, **menus, dialogs, touch rects
   and the pad keep the 4:3 coordinate system untouched** and the field fills the whole screen. Skip the border art (textures 7-10)
   when the field fills the width.
3. Full-screen fills that must cover the wide area (`FillRect(0, 0, 640, 384)` in fades, wipes, flashes, `DrawFar` background
   colour, encounter effects): one hook on `MtxGraphics3D::FillRect` (`0x372718` family) widening any rect that is exactly
   the 640x384 screen to the current full virtual rect, or (host-side hack) widen those quads inside gl1 when `S.vp` is the
   centred viewport. Fades during battles and menus need the same.
4. Battle (`BattleDraw` `0x385244`, `DrawBtlBg` `0x386d64`): everything is placed in 640x384; start with the battle viewport
   left centred and a stretched or edge-extended background behind it (override `DrawBtlBg`, texture 0xc content size + 4 px).
   Real battle widescreen needs the positions of the party/enemy formations (data) and the menus; treat as L.
5. World map (`MenuClass::ExecWorldMap`) and 3D-view maps: not traced; check them separately (I that the world map is a
   menu mode drawing in 640x384).
6. Touch: for the split design nothing changes outside the field; for **field taps** (NPC select, `MoveMainProcess` converts
   the touch to world coordinates around the view centre) the conversion assumes the 640-wide centre, so it has to learn `Vw/2`
   (I: look for the touch-to-world code in `MoveMainProcess` and `StartMessageSelect`, `0x3c490c`). Walking uses the pad (UI space), fine.
7. Host: `main_sdl.c`'s long-press settings gesture computes the border from the 640x384 box; it must switch to "outside the
   UI box" or use another trigger.

**Host only?** No, but small: an override of `SetViewPort`/Paint's pillar draw, one write to `FieldClass+0xc`, the `FillRect`
hook, the capacity constant. No logic change (the logic reads the same W; event scripts that position the camera use
`(W-640)/2`). **Risks:** (a) hard-coded 640x384 in field effects (`DrawEncountEffect`, `DrawFlash`, `DrawScreenFilter`,
`DrawBGLayerAnime`), found by the grep above, not each read; (b) events that show things at fixed screen positions;
(c) the player now sees more of a map than the designers planned (edges show far background; maps narrower than W are centred and
get a fill colour); (d) saves unaffected (view size is not saved, I). **Size:** M for the field, L for battle + UI anchoring.

**First step for A:** hook `FieldClass::Initialize` end to set `+0xc` to 384*aspect, make `Paint` skip the border art, and run the
town fixture at 1920x800 and 2560x1080 to see what draws wrong (culling, fills, scroll clamping). Expect fades to be the first
visible defect.

## 3. Higher frame rate (60 fps or more)

**How the game does it today (V).** `MainScene::Run` (`0x3f678c`) is called by every `render()`. It reads `GetCurrentTimeMillis`
(`clock_gettime(CLOCK_REALTIME)`), and if `now < next` and `next - now >= 8.333` it returns (constants read from the ELF:
`0x6f518` = 8.3333, `0x6f520` = 33.3333); otherwise it sets `next = max(next + 33.333, now)` and runs **one** logic step
(`App::run`). `MainScene::Paint` runs on **every** `render()`. Frame counter `frameCount` is incremented in `Run` on every call
but nothing reads it. So **the game already renders at the display rate (60) with logic at 30 Hz**: each logic state is drawn
twice (TIMING.md, RENDER.md). Sprite animation time (`MtxAnmCtrl::Exec`, +0x88 by +0x94) advances in the logic step; drawing
only reads it. Field motion is per tick: chara position is `+0x34 + +0x54` (x) and `+0x58` (y) in the 200-byte chara records at
`FieldClass+0xc68` (`DrawChara` `0x3bfed0`; I for the exact meaning), the camera per layer is in 0x30-byte records at the array pointed to by
`FieldClass+0xdba8` (+0 x, +4 y; used by `DrawChara` and `DrawMapChips`), written in the logic step.

**What would change.** Two approaches, no change to the 30 Hz logic either way:
- **A. Guest-state interpolation (recommended if done).** Keep the previous and current value of the few things that move
  (camera layer offsets, chara x/y, optionally effects), and on the render calls where `Run` returns early (the odd frames),
  have `Paint` draw with positions blended by the fraction of the tick elapsed, then restore the real values. Needs an
  override of `MainScene::Paint` (and a way to know whether this call ran logic: `MainScene+8`, the `next` double, or a flag set
  by an override of `Run`). Since the hook only swaps values around the draw call, **logic state and saves are never touched**.
  The sprite part positions inside animations (per part, from keyframe data) do not move smoothly in this scheme: only the
  anchor (chara position, camera) does. That already removes the main judder (walking, scrolling).
- **B. Vertex-stream blending in gl1.** Keep the previous tick's draw list and lerp matching vertices. A field frame is only
  about 20 draws, but tile batches change vertex count when the scroll crosses a tile (every 32 px), and sprite frames change UVs
  at 30 Hz, so index-matching needs fallbacks (snap on count/UV mismatch, snap on jumps larger than a threshold) and still
  glitches on wipes, fades and appearing sprites. Zero knowledge of the game, but lower quality. Suitable only as an option.
- Rates above 60: nothing to change for A; gate stays at 33 ms of game time, any render rate works (TIMING.md). Interpolation
  fraction = (now - last_tick_time) / 33.33.
- Clock hygiene (TIMING.md): feed the game a **monotonic** clock with a fixed epoch, so a wall-clock jump cannot stall logic.

**Host only?** B yes, A needs guest overrides (read-only of game state plus restore). **Risks:** UI hit-testing is untouched
(touch is read in the logic step only, `Run` zeroes the touch ratio after it); interpolated draws must not leak into state
that logic reads (restore immediately; `DrawChara` reads positions that `MoveMainProcess` also reads in the next tick).
Teleports (map change, event warp) must snap: detect a jump larger than a tile or a map-load/wipe state. Battle motion is
animation-driven, so gains there are small. **Size:** L (A), M (B, rough).

**First step for A:** instrument one field fixture: log, per `render()`, whether `Run` stepped, plus the player chara
`+0x34/+0x54/+0x58` and the layer scroll at `+0xdba8` array, while walking, to confirm they change once per tick by a constant step.
Then prototype B in gl1 (cheapest) with a toggle to see how bad the glitches really are before building A.

## 4. Speed-up / fast-forward and battle speed

**Where the tick rate is set (V).** Only in `MainScene::Run` (constants above); the game has **no** other clock use for logic
(TIMING.md: callers of `GetCurrentTimeMillis` are `MainScene::Initialize/Run`, play time in `GameClass::run`, sound refill
windows). Battles have no timers of their own: ATB, status durations, message waits and effect timelines are tick counts
(`BattleClass`, `MtxAnmCtrl`, `MtxEfcCtrl` advance in the logic step), so a faster tick speeds everything consistently.
There is also **no catch-up**: one logic step per accepted `render()`.

**In-game battle options already present (V).** The config menu (`MenuClass::ConfigFunc` `0x4013d0`) stores, at `GameClass+`:
`0x1a138` BGM volume, `0x1a13c` SE volume, `0x1a140` pad type (3 values), `0x1a14c` escape setting (2; `CheckEscape`), `0x1a150`
**battle speed** (6 values), `0x1a154` **message speed** (6 values), `0x1a158` battle menu cursor memory (2), `0x1a15c` minimap (2).
`BattleClass::InitBtl` (`0x383e2c`) maps `0x1a150` to `BattleClass+0x7de0` through a table at `0x318780` = 60, 76, 90, 100, 112, 124
and `0x1a154` to `+0x7de4` through `0x318798` = 16, 24, 32, 40, 48, 56. `+0x7de0` scales ATB charge, status durations and menu
timings (`SetMagicStatus`, `InitBtlStatus`, `CalcActivateParam`, `SetCommand` use it as a multiplier); `+0x7de4` is the wait
of top messages and action steps (`StartTopMessage`, `ChrActionExec`). Lower number = faster (I from the use; which end is
"fast" in the UI is unchecked).

**What would change.**
- **Fast-forward 2x (host only):** scale the game's `CLOCK_REALTIME` (and the other clock ids) by `k` in `imp_clock_gettime`
  (virtual = start + (real - start) * k). At 60 Hz rendering, 2x means a logic step on every render. Keep `time()` (save date)
  real. Toggle on a key / gamepad button, hold-to-run is natural. The host already has a virtual-clock path (`g_fixed_clock`).
- **More than 2x:** call `render()` several times per presented frame and suppress the extra frames (do not submit gl1 end-frame
  for them). Drawing in the skipped calls could be skipped by a `MainScene::Paint` override (check first that `GameClass::draw`
  has no side effects: font glyph requests are queued at draw time and uploaded in `MtxFont::Sync`, TEXT.md, so text appears after
  the next drawn frame, which is fine). Cap k by CPU: the recompiled logic step is cheap but not free.
- **Extra battle speed steps:** patch the two tables (rodata) or override `InitBtl`'s read so config value 0 maps to a smaller
  multiplier; this shortens status durations in lock-step with ATB, so balance is unchanged relative to the gauge (I).
- Audio: music is mixed on the host and does not speed up; mute or lower it while fast-forwarding. The game's sound stream
  refill window (100 ms of game clock, TIMING.md) just runs more often.
- Play time (`GameClass+0x1a130`, saved) counts game-clock ms, so it runs k times fast; scale back or accept.

**Host only?** Yes. **Risks:** play time; ATB feels different but stays consistent; skipped input (touch is sampled per tick; a
tap shorter than one tick is already handled by the host's queue). **Size:** S (clock scale), M (more than 2x with frame
skipping).

**First step for A:** a debug key that multiplies the clock by 2, check that field walking, a battle and a text box all just run twice
as fast, and that the title "tick" fades do too.

## 5. UI rework hooks

**Window frames and boxes (V).**
- `GameClass::DrawWindow` (`0x3e1998`, overload `0x3e1868`; 37 callers) fills two vertical gradient rects (`FillRect`, colours
  are literals in the function, alpha = argument) then calls
  `DrawWindowFrame` (`0x3e9628`) with frame style id `0x14`. `DrawBorderWindow` (`0x3e9ce4`, 25 callers) picks a style by mode
  (0, 1, 2) with HSB-derived tints and a pulsing variant; mode 0 goes straight to `DrawWindowFrame`.
- `DrawWindowFrame(g, style, x, y, w, h, alpha, tint)` is the common 9-piece frame: style indexes a table of 10-byte records in the
  UV data (`GameClass+0x4de58`, `+0x20`): per piece a texture index (`MtxTextureManager::Get(index + 1)`) and a source rect, and it
  builds one `MtxElementPrimitive` and issues `glDrawElements` for the whole frame (the only user of `glDrawElements`, RENDER.md). It also
  uses `MtxTextureManager::Get(1)` and `Get(2)`. Other direct callers: `DrawButton` (`0x3ea0dc`), `DrawMemberInfo` (`0x3ef3f0`),
  `JobsMenuItemListControl::Draw` (`0x3f6124`), `JobsMenuListControl::Draw` (`0x3f4980`), `JobsMenuHolizontalBar::Draw`
  (`0x418b4c`), both `MenuClass::DrawFlatButton` (`0x4116cc`, `0x411734`).
- Cursor: `GameClass::DrawCursor` (`0x3e18d0`, `0x3e8fb4`, `0x3e903c`, `0x3e9104`) and `DrawCursorSpr` (`0x3e8ddc`..`0x3e8f50`),
  `DrawMoveCursor` (`0x3e918c`), `DrawLayoutCursor` (`0x3e8064`): `DrawCursor` draws UV entry 0 of the cursor `MtxAnmData`
  (`GameClass+0x4de58`) with a 0-3 px bob from the tick counter `GameClass+0x17540 % 16`; battle uses `DrawMenuActCursor`
  (`0x387704`) and `DrawTargetCursor` (`0x397850`); 18 functions call `DrawCursor`.
- Text in boxes: `DrawFrameString` (`0x3e92d4`) and `MtxGraphics3D::DrawString` (see TEXT.md). Layout-driven screens use
  `DrawLayoutData` (`0x3e82a0`). Widgets: `MenuClass::DrawWidget` (`0x405ed8`), `MenuWidget::Update` (`0x4134a4`).

**What would change.**
- **Texture swap (host only):** the frame pieces, cursor, buttons and window art are normal textures from the pack. Replace them at
  upload in gl1 (same logical size, UVs unchanged, see 1) for a recolour or HD redraw of the existing shapes. Needs the texture index
  map from `DATAFILES.md` and a stable way to identify a texture (hash of pixels, or `MtxTextureManager` id seen at load).
- **Different frame shapes or fill colours:** edit the style table (data in the pack, B24) or override `DrawWindow` /
  `DrawBorderWindow` / `DrawWindowFrame` to draw with your own quads or a nine-slice at the same rect. The rects (x, y, w, h)
  are layout truth and are also the hit rectangles for touch, so keep them; only change what is drawn.
- **New layouts** (bigger menus, widescreen-aware menus) need guest overrides of each `Draw*` and of the matching rect/hit code
  (`MenuWidget::Update`, `SetTouchRect`, `JobsMenuSlidePad`); that is where UI hit-testing breaks.
- Fonts and text size are separate (see 1; text is host-rasterised, so a UI font change is host-only).

**Host only?** Retexturing yes; reshaping no. **Risks:** hit-testing and the gamepad cursor logic (`padui.c`, `GAMEPAD.md`) use the
same rectangles; textures shared between UI and field art (`MtxTextureManager` ids reused, I) so match by id and pixel hash, not by
size. **Size:** S (swap), M (own frame drawer), L (new layouts).

**First step for A:** log `MtxTextureManager::Get` ids with sizes during a field menu to list which textures make the frame,
cursor and buttons (B24 may have this); then try replacing one by a recoloured copy at upload.

## 6. Smaller items

- **Smoother character sprites:** sprite parts are single textured quads (`MtxAnmCtrl::Draw` -> `DrawImageEx`), drawn with LINEAR or,
  in the 3D view, NEAREST (see 1). A per-texture filter policy (sprites nearest/sharp-bilinear, text and UI linear) is host-only in gl1
  once you can tell textures apart (sprite atlases vs UI vs tileset). S.
- **Post-processing (CRT, scanlines, sharp-bilinear, colour grading):** gl1 already renders the whole frame to an offscreen target
  then blits with its own shader. Replacing or extending the blit pass is **host-only**, no game state involved; with SSAA the
  blit can include the downsample. S.
- **Debug / hidden options in the code (V):** `GameClass::SetDbgTextureFilters`/`SetDbgTextureFilter` (`0x3dcb8c`..`0x3dcb94`) are
  empty; `MtxTexture::SetInterpolateFilterDebug` (`0x37ee18`) only sets the two filters; `MenuClass::InitMemoryEditInfo`
  (`0x403818`) and `SetMemoryEditDialogConfirm` (`0x403828`) are stubs; the title has handlers for button ids 13 (purchase) and 14
  (trade-show demo mode) that nothing adds (FLOW.md); `PasswordScene` (`0x4172d0`..`0x417f50`) is an HTTP-driven password/mascot
  scene with no direct callers in the decompile (not traced further; I that it is dead); `ov_test` (`0x35fcc0`) belongs to the
  Vorbis library. No FPS counter, no debug menu, no cheat input found.
- **Integer scale / pixel-perfect:** an override of `SetViewPort` returning an integer multiple of 640x384 (or 320x192 art grid)
  centred, border art as today. S, host-only; needs the same touch-ratio update as `SetViewPort`'s tail (the function also writes the
  touch ratio at `GetTouchInfo()+0x674/0x67c`, so an override must write them too, INPUT.md).

## Why this order

1. **Filters, SSAA, shaders, fast-forward (S, host-only, no risk to saves or logic):** visible quality gain in an afternoon, and they
   share the gl1/import hooks A needs for the rest.
2. **Widescreen, field only (M):** the biggest visible change and the cleanest, because the field already has a parametric view
   size and its own ortho; keep every menu, battle and touch coordinate in the centred 640x384 box for the first version.
3. **UI reskin by texture swap (S-M)** once the texture ids are listed (B24).
4. **60 fps (L):** low value per effort (the game already presents at 60) and the quality depends on guest overrides for
   camera and chara positions; prototype the gl1 blending first to see if it is good enough.

## Open leads

- Touch-to-world conversion for field taps and `StartMessageSelect` under a wider view (not read).
- World map draw (`MenuClass::ExecWorldMap`) and 3D-view maps with W != 640; battle formation positions and the background texture
  size (0xc).
- Exact meaning of chara record `+0x34/+0x38/+0x54/+0x58` and the per-layer scroll record layout (needed for 3A).
- Which config value is "fast" for the two battle tables.
- Which textures are UI vs sprite vs tileset (needed for per-texture filter or reskin policy): `DATAFILES.md`.
