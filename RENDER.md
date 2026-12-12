# Render path (B1)

Written 2026-12-07 by worker B. Addresses are image offsets (as in `analysis/functions.tsv`).
**V** = verified (read in the code, or seen in a 1,500-frame headless GL log of the boot/title screens),
**I** = inferred.

"No callers" / "only caller" claims (`SetDestination`, `SetDestinationView`, `SetAlphaTest`,
`SetLineWidth`) were checked in the binary: no direct or PLT branch beyond those named, no data
relocation (so not in any vtable or pointer table) and no `adrp`+`add` of the address.

## What the renderer needs (short)

| Feature | Need |
|---|---|
| Framebuffer objects | **None.** No `glGenFramebuffers`/`glFramebufferTexture2D` imports exist, so no FBO can be created and there is no render-to-texture. The remaining calls are deletes in `MtxTexture::Release`, plus bind/status check in `SetDestination` (`0x370b58`) and bind 0 in `ResetDestination` (`0x370a10`), all unreachable: `SetDestination` and `SetDestinationView`, the only callers of the reset, have no callers (V) |
| Alpha test | **Never enabled.** Only caller of `SetAlphaTest` passes false; `glAlphaFunc(GL_GREATER, 0.01)` is still set (V) |
| Lighting, culling | Disabled every frame; no lights or materials imported. Normals are unused (V) |
| Mipmaps, TexSubImage | None. Level 0 only; updates re-upload the whole image (V) |
| Tex env | `GL_MODULATE` and `GL_BLEND` (with env colour) only; no combiners (V static) |
| Blend | `(SRC_ALPHA, 1-SRC_ALPHA)`, `(SRC_ALPHA, ONE)`, `(ZERO, SRC_COLOR)`, `(ONE_MINUS_DST_COLOR, ZERO / ONE / 1-SRC_COLOR)`, or off (V) |
| Fog | `GL_LINEAR` only, field 3D view only (V) |
| Depth | `LEQUAL`, mask on, buffer needed; clear colour+depth each frame (V) |
| Scissor | Used by menus, message boxes, world map, characters (V) |
| Line width | Never changed (`SetLineWidth` has no callers) (V) |
| Primitives | `TRIANGLES`, `TRIANGLE_STRIP`, `TRIANGLE_FAN`; also `POINTS`/`LINES`-family from the debug-style shape helpers (V) |
| Matrices | The game does all matrix maths itself and uses `glLoadMatrixf`; also `glPushMatrix`/`glPopMatrix`, `glTranslatef` (font only), `glLoadIdentity` (V) |

## Per-frame order (V)

`render` JNI (`0x41b50c`), size from the last `sizeChange(w, h)`:

1. First call: create `MtxView` (`0x37fde4`) with one `MtxGraphics3D`, and `MainScene` (`0x3f65a4`).
2. `MtxView::ReSizeGLScene` (`0x37fe5c`): viewport = full surface; projection and modelview = identity.
3. `MtxView::Run` (`0x37fea0`) calls `MainScene::Run` then `MainScene::Paint`.

`MainScene::Run` (`0x3f678c`) is the logic step, paced to **30 Hz**: it keeps a next-tick time
(+33.33 ms per tick) and returns early if the call is at least 8.33 ms ahead of it. It calls Java
`getKeyEvent` (bit 1 = back), updates touch, runs `App::run`, then calls Java `assignBackButton(bool)`.
`Paint` draws on **every** `render` call, so at 60 Hz each logic state is drawn twice.

`MainScene::Paint` (`0x3f69bc`):

1. Blend mode 1 (alpha); alpha test off; disable lighting and culling; enable depth test, `LEQUAL`, depth mask on.
2. `SetViewPort` (`0x3f6680`): **letterbox a 640x384 virtual screen** into the surface (scale =
   min(w/640, h/384), centred). Also stores the touch ratio (see INPUT notes later).
3. Projection = ortho(0, 640, 384, 0, near 0, far 1024), modelview identity (`0x371b98`).
4. `App::draw` → `GameClass::draw` (clear to opaque black, colour+depth) → `MainDraw` (`0x3d8b78`):
   scene switch (0 boot, 1 title, 3 field, 4 battle), then menu, save screen, purchase screen, dialog, wipe.
5. Full-surface viewport; if letterboxed, draw border art: textures 7 and 8 (left/right) or 9 and 10 (top/bottom).

Example: 1280x720 surface gives viewport (40, 0, 1200, 720).

## Coordinates and depth (V)

- 2D vertices sit at z = 0, which this ortho maps to NDC z = -1 (exactly on the near plane). With a
  [0, 1] clip range (WebGPU) use `z' = (z + w) / 2`, giving exactly 0. Depth test is on and passes
  because the buffer is cleared to 1 and the func is `LEQUAL`.
- Matrices are column-major, standard GL ortho/perspective.
- Scissor (`0x370fa8`) takes virtual top-left coordinates and converts them to GL bottom-left window
  pixels using the letterbox viewport and ratio.
- Matrix stack: the engine keeps its own copy (depth 8). `PushMatrix` pushes the GL stack of the
  **current** mode only; `PopMatrix` reloads both matrices and then calls `glPopMatrix` in the caller's
  mode. Give both modelview and projection a stack of 16 or more.

## 2D drawer

There is **no batching**: nearly every sprite is its own `glDrawArrays`.

`MtxGraphics3D::DrawImageEx` (`0x373aa4`; `DrawImage` `0x373a98` is the same with white tint):
`TEXTURE_2D` on; bind (below); float2 positions and float2 UVs from client memory, colour array off;
`TRIANGLE_STRIP`, 4 vertices; texture off; env mode back to `MODULATE`. Flags: rotation/mirror 0–7, and
an anchor mask. UVs = pixel rect / **texture** size (power of two), not the content size.

Shape helpers (`0x372718`–`0x373524`): texture off, float3 positions, one `glColor4f`, or a colour array
(`UNSIGNED_BYTE` x4 for `FillRect`, `FLOAT` x4 for gradient circle/ellipse).

Window frames: `GameClass::DrawWindowFrame` (`0x3e9628`) is the only user of `glDrawElements`
(`UNSIGNED_SHORT` indices, float3 positions, float2 UVs, **float4** colours when present). Primitive type is
presumably `TRIANGLES` (I: six vertices per quad).

State carries between helpers (for example, texture stays disabled after `FillRect`, client arrays are
toggled per draw), so the state tracker must follow GL semantics exactly rather than assume per-draw setup.

## Texture bind and tint (V)

`MtxGraphics3D::BindTexture(tex, colour)` (`0x3723ac`). Env mode comes from the texture (default
`MODULATE`; `PaletteCtrlClass` (`0x41407c`–`0x414630`) sets `BLEND` for fades and palette effects), or is
forced to `BLEND` while an effect "env colour mode" 1 or 2 is active.

- `MODULATE`: `glColor` = texture tint x draw colour.
- `BLEND`: env colour = tint x draw colour (alpha 1), `glColor` = an "add" colour (alpha = tint alpha x
  draw alpha). Per GLES1 this is `rgb = add*(1 - tex) + env*tex`, `a = glColor.a * tex.a`. The ubershader
  needs exactly this formula.

Blend mode numbers (`SetBlendMode`, `0x370884`, cached at +0x4a4): 0 off; 1 and 3 alpha; 2 additive;
4 multiply `(ZERO, SRC_COLOR)`; 5/6/7 as in the table. Modes other than 1 come from effect data
(`MtxEfcData::Draw`, `0x36c5a4`).

## 3D view (field)

- Only the field has a perspective camera, when the map's view type is 1 (`FieldClass+0xaf0 == 1`):
  `Set3DMode` (`0x3b5774`): fov 45, near 1, far computed from the view, `LookAt` camera tilted by a
  per-map value; `Set3DFog` (`0x3bede4`): linear fog, start = camera distance, colour from map data (V).
- Map tiles: `DrawMapChips` (`0x3bf1dc`) builds two `MtxPrimitive` batches per layer on the CPU (textures
  ids 0x6c and 0x6d), 6 vertices per tile at z = 0, then `DrawPrimitive` (`0x372230`): float3 positions,
  float2 UVs, optional `UNSIGNED_BYTE` colours, `glDrawArrays` (V).
- No 3D models were found: tiles, characters and effects are textured quads (I).
- Field and battle draw with **depth test off** (painter's order), turning it back on afterwards (V).
- Field art uses `NEAREST` in the 3D view when the texture's flag byte (+0x64) is set, else `LINEAR` (V).
- Battle (`BattleDraw`, `0x385244`): background, particles, sprite manager, screen effects, menus; all 2D (I).

### Camera and fog numbers (V)

`W`, `H` = the field view size (floats at `FieldClass+0xc`, `+0x10`).

- Distance `d = (H/2) / tan(22.5 deg)` (stored at `+0xf8ac`), so at depth `d` one world unit is one pixel of
  the view.
- Tilt: `a = 90 - 0.75*t` degrees, `t` = int at `FieldClass+0xfa00`. With `c` = a per-layer depth offset:
  target `(0, 0, -c)`, eye `(0, d*cos a, -d*sin a - c)`; the up vector is built by
  `camera3D::BuildUpVector`. `t = 0` looks straight at the map.
- `Perspective(45, W/H, 1, far)`: set first with far 1024 to unproject a point just past the bottom edge,
  then again with that distance as far.
- Fog: start `d`, end `d + (H/2)*sin(k)` where `k` is a byte of the map header (4096-unit fixed-point sine
  helper); colour from `FieldClass+0xf9d0`.
- Draw order (`DrawMapField`): far backgrounds, then `Set3DMode` + fog, background layer animations, map
  tiles and characters (`DrawMapAll`), fog off, effects, screen filter. UI follows in 2D (`DrawMainProcess`:
  timer, mini map, map name, text, money, widgets, fade, messages).
- Tile batches hold at most 3,276 vertices (546 tiles).

### Palette effects

There are no palette swaps at draw time and no re-uploads for them. `PaletteCtrlClass` (fade, mono, colour
change) only changes a texture's env mode, tint and add colour (`SyncTextureColor`, `0x413f70`) (V for the
fade and sync paths, I for the rest). Paletted textures therefore only need expanding once, at upload.

### No framebuffer readback (V)

`MtxGraphics3D::ReadPixels` (`0x3746d0`) is empty, and its caller `GameClass::CaptureScreen` is itself
unreferenced. Battle transitions do not need the previous frame.

### Sprite animation

- `MtxAnmCtrl::Exec` only advances a float time (`+0x88` by `+0x94`) while playing; it runs in the 30 Hz
  logic step, and drawing just reads it (V).
- Data (`MtxAnmData::SetData`): animations are 16-byte records (frame count, first frame, ...), frames are
  8-byte records starting with a signed 16-bit duration, parts are 20-byte records, source rects are
  10-byte records (texture index, x, y, w, h as s16) (V for sizes and those fields).
- Each part is one textured quad: push matrix, translate, optional rotate, colour multiply, `DrawImageEx`,
  pop (V). So no interpolation and one draw call per part.

### Draws per frame

Not measured: no field or battle has been run yet. From the code (I): map tiles cost a few calls (two
batches per layer), while characters, shadows, sprite parts, effects and window pieces are one call each,
plus one or two per string. Expect hundreds, not thousands. Count `glDrawArrays` in the headless GL log once
a scene can be forced (STATE.md).

## Textures (V)

`MtxTexture` layout: +0x04 GL name, +0x10 type (0 RGBA, 2 palette), +0x14 env mode, +0x18 tint rgba
(float4), +0x28 add colour (float4), +0x38/0x3c content size, +0x40/0x44 texture size, +0x48 CPU pixel
copy, +0x64 pixel-art flag, +0x68/0x6c min/mag filter.

| Upload site | Format |
|---|---|
| `CreateTexture` x3 (`0x37e1f4`, `0x37e3b8`, `0x37e4a8`), `SetImage2D`, `Flush` | `GL_RGBA`/`UNSIGNED_BYTE` |
| `LoadTextureFromICPBuffer` (`0x37e8f4`), "ICP" data | `GL_PALETTE8_RGBA8_OES`: 256 x RGBA8 palette (1,024 bytes), then w*h indices; size = w*h + 1024 |
| same function, "IN" data | decoded image → `GL_RGBA` |
| `MtxFont::Create`/`Resume`/`Sync` | `GL_ALPHA`/`UNSIGNED_BYTE` atlas, `NEAREST` |

Filters are `LINEAR` or `NEAREST`; wrap is `CLAMP_TO_EDGE` except the mini map, which can use `REPEAT`.

`glIsTexture` must return true for every live bound texture: the game treats false as a lost GL context
and re-uploads from its CPU copies.

## Text drawing (details in TEXT.md later)

`MtxGraphics3D::DrawString` (`0x374124`) projects the virtual position to viewport pixels, switches to a
pixel-space ortho for that viewport, then `MtxFont::DrawString` (`0x36f118`) draws all glyphs of a string
as one `TRIANGLES` call (float2 positions/UVs, `glColor4f`, `glTranslatef`), with an optional drop shadow
drawn first at +1,+1. So glyphs are rasterised at the output resolution (V).
