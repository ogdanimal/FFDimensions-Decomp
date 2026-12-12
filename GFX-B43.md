# GFX-B43: field map tiles (Graphics B: seams at 4K, tile-aware upscaling)

Worker B43, 12-08. V = read the decompiled code (and, for data counts, parsed the shipped files); I = inferred.
Addresses are guest offsets (Ghidra address minus 0x100000), as everywhere in docs/decomp.
Already known before this note: RENDER.md "3D view" (DrawMapChips builds two batches per layer, textures 0x6c/0x6d, 6 vertices per
tile, glDrawArrays, NEAREST in 3D when flag +0x64 set); DATAFILES.md 3.g (map blob, `mc<chipset>_<palette>.dat`, slots 0x6c/0x6d,
`+0xaf0` view mode). New here: the exact geometry/UV formulas, run merging, filter rule per view mode, layer order, recognition hooks.

## Summary for the Mac coder (read this first)

- Map geometry is gap-free: every tile quad edge is an exact integer (virtual units) shared bit-for-bit with its neighbour (V). The grid at
  4K is **not a gap**. It comes from the game's own UV rule plus the LINEAR filter it forces in 2D (I, see Q3/Q4).
- The game insets every quad's UVs by half a source texel on all four sides (so the 32 virtual px quad shows texels 0.5..31.5, a 32/31
  stretch) and, in 2D, sets GL_LINEAR on the sheet every frame. At 5.6 px per virtual unit (4K, 384 high) that gives a visible "pinch" at each
  tile border.
- Fix that matches your plan: upscale each 32x32 cell of the 512x512 sheet by k with edge clamping, then in gl1 rewrite the map quads' UV inset
  from 0.5 source texel to 0.5 upscaled texel (0.5/k source texel). Details in Q3 and Q6.

## Q1. One quad per tile, or one batch?

**Answer (V):** one CPU-built triangle batch per (layer, sheet), not one draw per tile. `FieldClass::DrawMapChips` (`0x3bf1dc`) is called once
per present layer by `DrawMapAll` (`0x3bef08`). It fills two `MtxPrimitive` objects (`FieldClass+0xdbb0` array, stride 0x60: index `2*layer` =
sheet in slot 0x6c, `2*layer+1` = slot 0x6d), then calls `MtxGraphics3D::DrawPrimitive` (`0x372230`) for each batch that got at least one tile.

- The primitives are created in `FieldSceneInit` (`0x3af8e4`): eight of them, mode 4 (GL_TRIANGLES), flag 1 = texcoords only (no colour array,
  no normals), capacity 0xccc = 3,276 vertices each (546 quads).
- `DrawPrimitive`: `glEnable(TEXTURE_2D)` + `BindTexture`, `glEnableClientState(VERTEX_ARRAY)`, `glVertexPointer(3, FLOAT, 0, p)`,
  `glTexCoordPointer(2, FLOAT, 0, p)`, colour/normal arrays disabled, one `glDrawArrays(TRIANGLES, 0, n)`, then disables the arrays and
  `TEXTURE_2D`, resets TexEnv to MODULATE (0x2100) if it was changed. No glDrawElements anywhere (V).
- **Horizontal run merging (V):** within one screen row of tiles (rows are the outer loop, 32 virtual units tall), consecutive tiles that are on
  the same sheet, in the same sheet row, and in consecutive sheet columns are emitted as ONE quad (two triangles, 6 vertices) whose UV
  spans the whole run. So a path drawn from sheet cells that are adjacent in the sheet has no border at all inside the run; borders (and the
  seam artefact) appear only at run ends.
- Draws per frame for the map: 2 per present layer at most (a batch is drawn only if it received a quad), layerCount is always 4 in all
  1,679 maps (V, parsed all `mpk` files), present layers: 0 in 24 maps, 1 in 111, 2 in 1,400, 3 in 143, 4 in 1. So typically 2 to 4
  `glDrawArrays` per frame, hard maximum 8. The encounter-transition zoom (`DrawEncountEffect` `0x3c13fc`) calls `DrawMapField` too, with
  a scale of `1 + 0.6*t + 0.8*|sin|` (V), so the same batches are drawn magnified.
- Vertex count per batch in practice: rows x runs x 6; the row loop covers (screen height + 128) / 32 rows in 2D, more in 3D (see Q2).

**What the Mac coder should do:** recognise these draws by (texture = a map sheet, see Q6). Do not rely on vertex count. Per-quad processing in
gl1 is easy because the batch layout is fixed: 6 vertices per quad in the order below (two triangles).

## Q2. Tile geometry and the screen formula

**Answer (V):** tile = 32x32 sheet texels = 32x32 virtual units. Virtual units are the field view, `FieldClass+0xc` x `+0x10` (W x H, 640 x 384
today, WIDESCREEN.md; 16:9 gives a wider W). `DrawMapField` (`0x3beb1c`) sets an ortho of x in [-W/2, W/2], y in [-H/2, H/2] (y down,
`Ortho(-W/2, W/2, H/2, -H/2, 0, 1024)`), identity modelview, then scales by the zoom parameter (1.0 normally) and, in 3D view, `Set3DMode` first.

Per tile quad in `DrawMapChips(layer, scrollX, scrollY)` (`scrollX/Y` = the layer's two ints at `FieldClass+0xdba8` record `layer*0x30 + 0x28/0x2c`):

    originX = W/2 + scrollX          (FieldClass+0xfc14 + scrollX; +0xfc14 = W/2, +0xfc18 = H/2, set each frame)
    originY = H/2 + scrollY
    x0 = col*32 - originX            x1 = x0 + 32 * runLength
    y0 = row*32 - originY            y1 = y0 + 32          z = 0
    triangles: (x0,y0) (x1,y0) (x0,y1)   then   (x1,y0) (x1,y1) (x0,y1)

- All of `col, row, scrollX, scrollY` are ints (scroll values are int, V from `GetCurrentScrollX`, `MoveScroll`), W/2 and H/2 are exact for
  640 x 384 (and for any even W). So positions are exact integers in virtual units; there is no sub-pixel scroll in the virtual space (V).
- **Neighbours share exact edge coordinates** (V): the next quad's x0 is computed from the same integers (or run end `x0 + 32*n` on exact
  floats); the next row's y0 is `row*32 - originY`, equal to the previous row's `y0 + 32` exactly. Rasterisation is therefore watertight; no gaps
  or overlap at any output size (I for the rasteriser rule, V for the inputs). The remaining fractional part is only the **output scale**: at
  3840x2160 with H = 384 one virtual unit is 5.625 pixels, a tile is 180 px, a texel 5.625 px, so borders land on fractional pixels (I: the
  uneven 5/6 px texel widths are the same effect nearest would show).
- Wrap-around layers (header flags at layer record +3 / +4): tile indices are taken modulo the map size; nothing else changes (V).
- Visible range: rows `(originY' - (H/2 + 96)) / 32` to `(.. + H/2 + 32) / 32`, where the 96 and 32 are extra rows that the 3D tilt needs; in
  2D the extra rows are drawn off screen (V).
- **3D view (57 of 1,679 maps, DATAFILES 3.g.1):** vertices are the same flat quads at z = 0; the camera matrices (`Set3DMode` `0x3b5774`)
  tilt/perspective them. The tile columns of each row are found by unprojecting the row's end points (`UnProject`, `Project` with the saved
  matrices at `FieldClass+0xf8cc/0xf90c/0xf94c`), so the column range per row is wider. Same exact-shared-edge property because the inputs
  are identical floats.

**What the Mac coder should do:** nothing for geometry in 2D. If you ever want sub-pixel snapping, snap the vertex x/y of map batches to
output pixels after the ortho (only makes sense when the output scale per virtual unit is an integer, e.g. 1080p = 2.8125 and 4K = 5.625 are
not). Do not snap: it creates the uneven gaps the game never has.

## Q3. UV computation

**Answer (V):** UVs are texel-based, normalised by the sheet size, with a **half-texel inset on all four sides** of each quad.
For a quad covering `n` sheet-adjacent cells starting at sheet column `c`, sheet row `r`:

    invW = 1 / MtxTexture+0x40 (texture width),  invH = 1 / +0x44 (height)       [both 512]
    u0 = (c*32 + 0.5) * invW          u1 = ((c+n)*32 - 0.5) * invW
    v0 = (r*32 + 0.5) * invH          v1 = ((r+1)*32 - 0.5) * invH
    vertices (x0,y0)->(u0,v0) (x1,y0)->(u1,v0) (x0,y1)->(u0,v1) ; (x1,y0)->(u1,v0) (x1,y1)->(u1,v1) (x0,y1)->(u0,v1)

- The 0.5 inset is in the code as the float constants +0.5 / -0.5 (V). Consequence (I, arithmetic): a 32-unit quad shows only 31 texels of
  source, so each tile is stretched by 32/31 and its outermost texel columns/rows appear half width; texel 31 of one cell and texel 0 of the
  next screen cell sit directly side by side with no interpolation between them. With NEAREST this is invisible; with LINEAR at 5.6x
  magnification it is a faint periodic step/pinch at every tile border: this is the "grid" the Mac worker saw (cause I: not run, but it
  matches "visible with linear, invisible with nearest, clearest on smooth dirt").
- Tiles are packed **edge to edge, no padding**: the file is 512x512 with content size 512x512 (V from all 170 ICP sheets: header
  `ICP`, version byte 1, content w/h 512/512, texture w/h 512/512), 16 columns x 16 rows = 256 cells of 32x32 per sheet.
- **Chip id encoding (V):** tile u16 = `sheet << 8 | row << 4 | col`; `sheet` 0 -> slot 0x6c, 1 -> slot 0x6d; `row, col` are 0..15; tile value 0
  (sheet 0, row 0, col 0) means "no tile, draw nothing". The id goes first through `GetUpdateChipIDOfPosition` (`0x3be308`), which resolves
  **animated chips** by returning the base id plus a frame offset from the global timer (`FieldClass+0xc34` divided by a per-chip speed
  byte); so animation (water etc.) = the game switches to a different cell of the same sheet. There is no UV scroll and no texture re-upload
  (V). Cell lookups for the chip type table are at `FieldClass+0xdaf0`.

**What the Mac coder should do:**
1. Upscale per cell (32x32 -> 32k x 32k) with edge clamping (never read outside the cell), assemble the sheet as `512k x 512k`. Because UVs
   are normalised, the game's UV values stay valid for the bigger texture.
2. In gl1, for batches that use a map sheet, rewrite the inset: for every vertex, texel coordinate `t = u * 512` (same for v) with
   `t mod 32 == 0.5` -> `t' = t - 0.5 + 0.5/k`; `t mod 32 == 31.5` -> `t' = t + 0.5 - 0.5/k` (that is, inset by half an UPSCALED texel instead of
   half a source texel). Quads from merged runs: the same rule works at the two ends (interior joins of a run are plain interpolation).
   The sampled area is then 32k - 1 upscaled texels instead of 31 source texels, i.e. the pinch shrinks from 1/31 to 1/(32k) of a tile, and the
   LINEAR taps at the quad edge land exactly on the cell's own edge texel centres, so no neighbouring cell is ever read.
3. Do not drop the inset to 0 with the original sheet: LINEAR would then blend in the next cell of the sheet, which is an unrelated tile
   (worse seam; the game's inset is there for this reason).
4. Optional stage 2 if the faint step is still disliked: the whole layer arrives as one batch with exact integer positions, so gl1 can look
   up each quad's neighbours and give a tile's border texels the neighbour's colours; that is a new feature (M), not needed for the fix.

## Q4. Texture parameters on map sheets, and other uses of the sheets

**Answer (V):**
- Upload (`MtxTexture::LoadTextureFromICPBuffer` `0x37e8f4`, "ICP" branch): `glGenTextures`, initial MIN and MAG = LINEAR (0x2601),
  WRAP_S and WRAP_T = CLAMP_TO_EDGE (0x812f), `glCompressedTexImage2D(TEXTURE_2D, 0, GL_PALETTE8_RGBA8_OES, 512, 512, 0, 512*512+1024, data+4)`
  (size = 1,024 palette bytes + 262,144 indices), no mipmaps. `FieldClass::LoadChipImage` (`0x3bb5e0`) then sets NEAREST/NEAREST (0x2600) once.
- **Every frame**, `DrawMapChips` re-sets the filter after `BindTexture` (only if the GL name is non-zero), for both sheets: **NEAREST if the
  texture's pixel-art flag (`MtxTexture+0x64`, = bit 0 of ICP header byte 3) is set AND the field is in 3D view (`FieldClass+0xaf0 == 1`),
  otherwise LINEAR** (V). All 170 ICP map sheets have header byte 3 = 1 (V, scanned `mc*_*.dat`), so: **2D maps (1,622 of 1,679, every map
  starts in 2D) are drawn LINEAR; 3D-view maps are drawn NEAREST.** This is exactly why a seam is only seen on linear. A gl1 override of the
  filter therefore has to happen at draw time (the game re-sets it every frame), not on `glTexParameteri` at load.
- Wrap: CLAMP_TO_EDGE always (the mini map's 0x6e texture is the REPEAT exception, not a tile sheet).
- Texture slots 0x6c and 0x6d are used **only** by map chips (V: the only `GetTexture(0x6c/0x6d)` or `+0x6c` slot users are `LoadChipImage`,
  `DrawMapChips`, and the dispose paths `FieldImageDispose`, `ReleaseFieldImage`, `ReleaseField3DData`, `ReleaseOfInit`, `InitInit`).
  The mini map is texture 0x6e (`CreateMiniMapImage` `0x3c314c`) built separately; animated tiles are cells of the same sheet (Q3); characters,
  shadows and effects use other slots; no sprite is drawn from these sheets.
- Palette effects (fade, mono, colour change) do not re-upload: they change the texture's env/tint/add colours (RENDER.md); the sheet
  is expanded once at upload (the file `mc<chipset>_<palette>` picks a recolour, `_0` is the fallback).
- Anomaly (V for the bytes, I for effect): one file, `mc7_3.dat`, is a bare PNG, not ICP. `LoadTextureFromICPBuffer` only accepts the `IN`
  and `ICP` signatures, so loading it would fail (I: probably never requested, no map checked).

**What the Mac coder should do:** force whatever you want on map sheets at draw time (e.g. LINEAR on the upscaled sheet, or sharp-bilinear
shader if the host has one); the game's every-frame NEAREST/LINEAR switch must be overridden after its `glTexParameteri` calls, not before.

## Q5. Layers, order, sprites between layers

**Answer (V unless marked):** `layerCount` = 4 in every map; each layer record is 0x28 bytes at `FieldClass+0xdc40` (byte 0 = present,
+2 = attribute-effect mode, +3/+4 = wrap in x/y, +0x10 = tile array pointer u16[W*H], +0x20 = attribute plane). Typical maps have 2 present layers
(ground + upper), a few 3, one 4.

Draw order is decided by `SortIndexOfChara` (`0x3bf95c`), which builds one list of up to 0x144 entries, each with a sort key, then calls
`GameClass::IndexSort`; `DrawMapAll` walks the sorted list and, per entry, draws an effect (type 4), a map layer (type 2) or a character (type 1):

- Map layer key = `layerIndex - layerCount` for layers with index <= `FieldClass+0xdc2c` (a per-map header byte): these are **behind all
  characters** (the key is a small negative number). Layers with index > `+0xdc2c` get key = `layerIndex * 0x30000 + layerIndex - layerCount`: **in front
  of** characters whose key is below that (V for the formula, I for "behind/in front" reading the key as ascending order, which matches the
  loop). So the lower layers (ground) draw first, then characters sorted by their y (plus a per-class bonus of 1/4/7 x 0x10000 depending on
  chara flags), then upper layers: **yes, sprites draw between layers** (I; the exact interleave per class not decoded).
- Effects (type 4) take their own `+0x11c` field shifted by 16 (| 0xffff in 2D): V for the formula, effect order not decoded.
- Depth test is off for all of it (RENDER.md); order is painter's order; the same two batches per layer are drawn fresh each time `DrawMapChips`
  is called for that layer (the batch of sheet 0 is drawn, then the batch of sheet 1).
- **Per layer, sheet 0 is drawn before sheet 1** (the DrawPrimitive calls are at the end, 0x6c batch first). Within a batch quads are in row
  order. Transparent chips rely on the palette alpha (alpha test/blend state is whatever the field set; not part of `DrawMapChips`) (I).
- The background colour layer under all this (`DrawMapChipBgColor` `0x3bf93c`) is a `FillRect(x,y,32,32)` helper that `DrawMapChips` does not
  call; far backgrounds (`DrawFar`) and background-layer animations (`DrawBGLayerAnime`) are drawn before the layers (V, DrawMapField order).

**What the Mac coder should do:** nothing for order; a per-layer batch has a fixed texture so a per-draw cache keyed by (texture id) is enough.

## Q6. Where map sheets are loaded; how to recognise one and its tile size

**Answer (V):**
- Load path: `FieldClass::LoadMapInfo` (`0x3bb03c`, called when a map is entered) reads the chipset id (`s8`) and palette id from the map header and calls
  `FieldClass::LoadChipImage(slot, chipset, palette)` twice, slot 0 and 1 (`0x3bb5e0`). It skips the work when the same chipset/palette is
  already loaded ("recycle"), frees a slot when the chipset is -1. It formats `mc%d_%d.dat` (chipset, palette), falls back to `mc%d_0.dat`
  if the palette file does not exist, then `MtxTexture::LoadTextureFromICPFile(GetTexture(slot + 0x6c), name, fileManager)` (`0x37eb1c`) -> `LoadTextureFromICPBuffer` -> the GL calls in Q4.
- `GameClass::LoadMapChipImage` (`0x3f3648`) does the same through `PaletteCtrlClass::ReadResourceImageForICP` (`0x413c44`) for an arbitrary slot;
  I found **no direct caller** in the decompile (V for the search; maybe a vtable or dead; unverified whether the binary has a data reference).
- Tile size: always 32x32 virtual units = 32x32 texels on a 512x512 sheet (constants in `DrawMapChips`, V). It is not stored in the file.
- The 170 map files: `mc<chipset>_<palette>.dat`, ICP v1, content 512x512, texture 512x512 (V); one PNG outlier `mc7_3.dat` (Q4).

**How gl1 can recognise a map sheet without guessing (I; options in order of reliability):**
1. Draw-time identity: the game's `MtxTexture` objects for slots 0x6c / 0x6d have the GL name at `+4`. At a `glDrawArrays` from
   `DrawMapChips` the bound texture is one of them. Reading guest memory `MtxTextureManager::Get(0x6c / 0x6d)` (the manager is at
   `GameClass + 0x173f8`; `GetTexture(int)` is `0x3d6674`) gives the two names; build the set once per map load.
2. Load-time flag: wrap the recompiled `FieldClass::LoadChipImage` (`0x3bb5e0`): set a "next upload is a map sheet" flag before the call,
   clear after; the first `glCompressedTexImage2D` inside (PALETTE8 512x512) is the sheet. Cheap and exact.
3. Heuristic (fragile): PALETTE8 512x512 textures are also used by other ICP images (e.g. `sys_etc_img` 512x512, fldchr/efc sheets), so size alone
   is not enough. If you must, combine with "draw has texcoords only, GL_TRIANGLES, no colour array, vertex count a multiple of 6, UV
   fractional part of the corner texels is 0.5 mod 32": that signature matches only map batches in this game (I, not verified against all
   other primitives).

## Claims not verified statically

- That the half-texel inset/32:31 stretch plus LINEAR is the full cause of the visible grid (arithmetic and the filter rule are V; the visual
  cause matching the Mac report is I; needs a 4K screenshot A/B with the UV rewrite).
- Whether the draw order interleave "layers above `+0xdc2c` in front of characters" is exactly right per class (formula V, reading I).
- Meaning of header byte `+0xdc2c` per map (read from the map blob, not tabulated).
- Whether `mc7_3.dat` (PNG) or `LoadMapChipImage` is ever reached at run time.
- Alpha/blend state of the map batches (set outside `DrawMapChips`).
- Draws per frame were counted from code and data, not from a run.

---
Orchestrator check (12-08, Capstone): DrawMapChips 0x3bf1dc holds the inset constants (fmov #0.5 at 0x3bf218 and 0x3bf6d8, #-0.5 at 0x3bf6b4) and both filter choices per pass (NEAREST 0x2600 at 0x3bf318/0x3bf3c8, LINEAR 0x2601 at 0x3bf328/0x3bf3d8), matching Q3/Q4. Names of 0x3bf1dc DrawMapChips, 0x372230 MtxGraphics3D::DrawPrimitive, 0x3bb5e0 FieldClass::LoadChipImage match functions.tsv. Seam cause (inset + LINEAR) still needs the 4K A/B run (M).
