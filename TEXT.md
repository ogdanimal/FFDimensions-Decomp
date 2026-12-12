# Text (B2)

Written 2026-12-07 by worker B. Addresses are image offsets. **V** = verified in code, **I** = inferred.

## The two Java calls (V: guest callers and the Java decompile)

Guest callers: `MtxFont::Create` (`0x36eb4c`) and `SetSize` (`0x3701c0`) call `getFontHeight`;
`CreateUniCharGlyph` (`0x36fb9c`) calls `drawFont`.

- `int getFontHeight(float textSize)` = `ceil(-ascent + descent)` of the default Android `Paint` at that size.
- `int[] drawFont(String ch, int cell, float textSize, int yOff)`:
  - `ch` is **one character** (its UTF-8 bytes), `cell` is unused by Java, `yOff` is 0.
  - `h = getFontHeight(textSize)`; antialiased `drawText(ch, 0, -ascent)` into an `h`x`h` ARGB bitmap.
  - Returns `h*h + 2` ints: `[0] = (int)measureText(ch)` (advance in pixels), `[1] = h`, then the
    pixels, row-major, stride `h`. The guest reads **only the alpha byte** (top byte of each int).

## Sizes (V)

- `App::initFont` (`0x3adaa8`): `scale` = letterbox scale, `min(vpW/640, vpH/384)` (font+0xe8). Creates the
  font with base size 24, turns the drop shadow on (+0xec), sets current size 16.
  `App::checkFont` (`0x3adbb8`) re-creates it whenever the surface size changes, and so does resume.
- `cell = (int)(24*scale)` pixels (+0x04).
- `ratio = (int)(24*scale) / getFontHeight((int)(24*scale))` (+0x20).
- `SetSize(n)`, n in virtual units (12, 14, 16, 20 at fixed call sites, a few computed):
  `textSize = ratio * n * scale` (+0x0c), so the font's **line height** comes out as about `n*scale` pixels.

**Consequence for the host fonts (important):** because `ratio` normalises the line height, a font with a
taller ascent+descent renders visibly **smaller** letters. Noto Sans is about 1.36 x size and Noto CJK
about 1.45, against about 1.17 for Android's Roboto (I: font-file values, not measured on a device).
To match the original, report Roboto-like vertical metrics from both calls
(`h = ceil(1.171875 * textSize)`, baseline at `0.927734 * textSize` from the top) while drawing Noto
glyphs. That is also what Android does for CJK: fallback glyphs sit on the primary font's metrics (I).

`h` should not exceed `cell`: the guest copies `h` rows of `h` pixels into a `cell`x`cell` buffer. With
size 24 and a fractional `24*scale` the ceil can give `cell+1`; clamping `h` to `cell` is safe (I).

## Glyph cache and atlas (V)

- 200 slots, keyed by (character, size). The "character" is the UTF-8 bytes packed little-endian into
  an int, not a code point (`GetUTF8Char`, `0x37bb6c`). Least recently used slot is reused.
- Atlas: `GL_ALPHA`, `NEAREST`, width `pow2(cell*15)`, `columns = width / cell`,
  height `pow2(cell * ceil(200/columns))`. At 1280x720: cell 45, 1024x512, 22 columns.
- Stored advance = `min(measureText, cell)`; for U+0020 at least `textSize/2`. (The code also tests for
  the ideographic space with a code-point value that the packed form never equals, so that case is dead.)
- Missing glyphs are queued (max 200) and rasterised on the spot into the CPU atlas, but a string with a
  not-yet-uploaded glyph is **not drawn** that frame. `GameClass::run` calls `MtxFont::Sync` (`0x36fa58`)
  each logic tick, which re-uploads the whole atlas. New text therefore appears one tick late.
- Glyph struct (0x28 bytes): +0x00 char, +0x04 size, +0x08 advance, +0x0c height, +0x10 slot,
  +0x14 uploaded flag, +0x18/+0x20 list links.

## Drawing and layout (V)

- Each glyph quad is `advance` wide and `h` tall, taken from the left of its cell, so ink left of x=0 or
  right of the advance is cut off. Space, newline and BEL get no quad.
- All glyphs of one string go in a single `TRIANGLES` draw; shadow first at +1,+1 pixel with colour
  rgb x 0.2, alpha x 0.8. Colours are RGBA8888 packed (R in the top byte).
- String width (virtual units) = sum over glyphs of `(int)(advance / scale)`.
- `MtxGraphics3D::DrawString(str, x, y, align)` (`0x374124`): align bit 1 (2) centre, bit 2 (4) right,
  bit 4 (16) vertically centre, bit 5 (32) bottom. y is the top of the line.
- Wrapped text `MtxFont::DrawStringR` (`0x36f5c4`): max width in virtual units; line `i` at
  `y + scale*n*i + 2*max(0, i-1)` pixels. Line breaks (`CalcWordEnd`, `0x36e7f0`) depend on the language
  id at font+0xa0: ids 1–5 and above 8 break at spaces and after hyphens (id 2, French, keeps spaced
  punctuation and guillemets with their word); ids 0, 6, 7, 8 break between any two characters.
- The `_ShiftJis` variants have no callers (I: by name only).

## What the current stub gets wrong

`src/runtime/jni.c` returns the right array shape with blank pixels. Its width estimate multiplies by the
byte length of the character, so non-Latin text is spaced about 3x too wide.

## Language (B10)

**V** = verified in code or the extracted `main.obb`, **I** = inferred.

### How it is chosen (V)

- Java reads **one byte from the APK's raw resource `language`** at start (`orig/raw/language.dat`, value 1
  here; 0 if unreadable). The device locale is not consulted.
- Native asks once, `getLanguage()`, in `GameClass::Initialize` step 0 (through `GetLanguageType`,
  `0x37ff5c`, an identity map for 0–8, else 1).

| `getLanguage` | Internal index (`GameClass+0xc`) | Language |
|---|---|---|
| 0 | 0 | Japanese |
| 1 | 1 | English |
| 2 | 2 | French |
| 6 | 3 | Chinese (Simplified) |
| 7 | 4 | Chinese (Traditional) |
| 8 | 5 | Korean |
| 3, 4, 5 | 1 | German, Italian, Spanish: no text in the data, English is used and the font language is left unset |

So the launcher should offer six languages: 0, 1, 2, 6, 7, 8. Everything needed is in the one pack.

### Data (V)

**All six languages are in the same files**; there are no per-language files.

| File | Contents |
|---|---|
| `system_message.dat` | system, menu and battle text. Little-endian u32 section count (15), then u32 offsets |
| `msg<scenario>.dat` (0–15) | story text for the scenario in `GameClass+0x19fe0` |

A string table is: u16 big-endian entry count; per entry, for each of the six languages in internal order, 1
to 3 strings (the number depends on the table; story tables have 2); each string is u16 big-endian length,
UTF-8 bytes, NUL. The loader (`LoadMessageData_UTF8`, `0x3dd804`) keeps only the strings of the current
language.

(`sysmes.dat` holds Shift-JIS text; no reference to it was found, so it looks like a leftover (I). The Java
`loadFile` with `ja.lproj`-style folders is not called by native.)

### Other effects of the setting

- Japanese shows an extra boot logo and uses a different title logo effect (V).
- English and French use the smaller font variant (`IsSmallFontUseLanguage`, `0x3d67fc`) (V).
- Line breaking and quotes differ by the font's language id (see above).

### Switching at runtime

**The game has no language option**: `SetLanguageType` (`0x3d6758`) and `SetJigenLanguageType`
(`0x3d67c4`) have no references in the binary (V). Text is loaded at the boot scene (and story text per
scenario), so the simple, safe way is to apply the choice at start-up through `getLanguage`. A live switch
would need `SetLanguageType`, then `LoadMessageData` (`0x3dcc58`), the story reload, the glyph cache cleared
and open widgets rebuilt; not worth it (I).

The runtime already has `g_language = 1` in `jni.c`; making that a command-line or settings value is all M3
needs.
